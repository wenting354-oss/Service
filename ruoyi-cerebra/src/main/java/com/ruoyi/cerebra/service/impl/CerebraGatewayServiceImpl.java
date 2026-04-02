package com.ruoyi.cerebra.service.impl;

import java.net.URI;
import java.net.URLEncoder;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import java.util.function.Consumer;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;
import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONObject;
import com.ruoyi.common.core.domain.AjaxResult;
import com.ruoyi.cerebra.config.CerebraProperties;
import com.ruoyi.cerebra.domain.CerebraBizLog;
import com.ruoyi.cerebra.domain.CerebraEventTrace;
import com.ruoyi.cerebra.domain.CerebraQueryRequest;
import com.ruoyi.cerebra.domain.CerebraSession;
import com.ruoyi.cerebra.mapper.CerebraBizLogMapper;
import com.ruoyi.cerebra.mapper.CerebraEventTraceMapper;
import com.ruoyi.cerebra.mapper.CerebraSessionMapper;
import com.ruoyi.cerebra.service.ICerebraGatewayService;

@Service
public class CerebraGatewayServiceImpl implements ICerebraGatewayService
{
    private static final Logger log = LoggerFactory.getLogger(CerebraGatewayServiceImpl.class);

    @Autowired
    private CerebraProperties properties;

    @Autowired
    private CerebraBizLogMapper bizLogMapper;

    @Autowired
    private CerebraSessionMapper sessionMapper;

    @Autowired
    private CerebraEventTraceMapper eventTraceMapper;

        private final HttpClient client = HttpClient.newBuilder()
            .version(HttpClient.Version.HTTP_1_1)
            .build();

    private final Map<String, String> activeModules = new ConcurrentHashMap<>();

    public CerebraGatewayServiceImpl()
    {
        activeModules.put("asr", "vosk_asr");
        activeModules.put("vl", "dummy_vision");
        activeModules.put("policy", "text_policy");
        activeModules.put("brain", "llm_brain");
        activeModules.put("tts", "sambert_tts");
    }

    @Override
    public AjaxResult query(CerebraQueryRequest request)
    {
        String sessionId = ensureSessionId(request);
        touchSession(sessionId, request.getUserId(), "ACTIVE", "HTTP");
        try
        {
            JSONObject payload = new JSONObject();
            payload.put("query", request.getQuery());
            payload.put("session_id", sessionId);
            payload.put("user_id", request.getUserId());

            HttpRequest httpRequest = HttpRequest.newBuilder()
                    .uri(URI.create(properties.getBaseUrl() + properties.getQueryPath()))
                    .timeout(Duration.ofMillis(properties.getTimeoutMs()))
                    .header("Content-Type", "application/json")
                    .POST(HttpRequest.BodyPublishers.ofString(payload.toJSONString(), StandardCharsets.UTF_8))
                    .build();

            HttpResponse<String> response = client.send(httpRequest, HttpResponse.BodyHandlers.ofString(StandardCharsets.UTF_8));
            JSONObject json = JSON.parseObject(response.body());
            String reply = json.getString("reply");
            request.setSessionId(sessionId);
            saveBizLog(request, reply, "ruoyi-cerebra");
            return AjaxResult.success(json);
        }
        catch (Exception e)
        {
            log.error("调用 cerebra python 失败", e);
            appendTrace(sessionId, "ERROR", JSONObject.of("message", e.getMessage()), null, "ruoyi-cerebra");
            return AjaxResult.error("调用 cerebra python 失败: " + e.getMessage());
        }
    }

    @Override
    public void streamQuery(CerebraQueryRequest request, Consumer<JSONObject> eventConsumer)
    {
        String sessionId = ensureSessionId(request);
        String userId = request.getUserId();
        String query = request.getQuery() == null ? "" : request.getQuery();
        touchSession(sessionId, userId, "ACTIVE", "WS");
        emit(eventConsumer, sessionId, "ASR_FINAL", JSONObject.of("text", query), 1L);
        emit(eventConsumer, sessionId, "VL_PERCEPTION", JSONObject.of("text", "当前会话未上传视觉帧，使用文本模式"), 1L);
        emit(eventConsumer, sessionId, "ACTION_READY", JSONObject.of("action", "TOOL_CALL", "tool", "ask_brain"), 1L);
        emit(eventConsumer, sessionId, "TOOL_CALL", JSONObject.of("tool", "ask_brain", "query", query), 1L);

        String reply = streamFromPython(query, sessionId, userId, eventConsumer);
        boolean fallbackUsed = false;
        if ((reply == null || reply.isEmpty()) && query != null && !query.isEmpty())
        {
            log.warn("SSE 未返回有效 reply，回退为同步 query，sessionId={}", sessionId);
            CerebraQueryRequest fallbackReq = new CerebraQueryRequest();
            fallbackReq.setQuery(query);
            fallbackReq.setSessionId(sessionId);
            fallbackReq.setUserId(userId);
            AjaxResult fallbackResult = query(fallbackReq);
            String fallbackReply = extractReply(fallbackResult);
            if (fallbackReply != null && !fallbackReply.isEmpty())
            {
                fallbackUsed = true;
                reply = fallbackReply;
                emit(eventConsumer, sessionId, "BRAIN_OUTPUT", JSONObject.of("reply", fallbackReply), 8L);
            }
        }

        if (reply != null && !reply.isEmpty())
        {
            CerebraQueryRequest reqForLog = new CerebraQueryRequest();
            reqForLog.setSessionId(sessionId);
            reqForLog.setUserId(userId);
            reqForLog.setQuery(query);
            if (!fallbackUsed)
            {
                saveBizLog(reqForLog, reply, "ruoyi-cerebra-stream");
            }
            emit(eventConsumer, sessionId, "TTS_REQUEST", JSONObject.of("text", reply), 2L);
            emit(eventConsumer, sessionId, "TTS_AUDIO_READY", JSONObject.of("sampleRate", 16000, "durationMs", Math.min(5000, Math.max(600, reply.length() * 45))), 20L);
        }
    }

    @Override
    public int saveBizLog(CerebraQueryRequest request, String replyText, String source)
    {
        CerebraBizLog logEntity = new CerebraBizLog();
        logEntity.setSessionId(request.getSessionId());
        logEntity.setUserId(request.getUserId());
        logEntity.setQueryText(request.getQuery());
        logEntity.setReplyText(replyText == null ? request.getReply() : replyText);
        logEntity.setSource(source);
        return bizLogMapper.insertCerebraBizLog(logEntity);
    }

    @Override
    public int touchSession(String sessionId, String userId, String status, String connectionType)
    {
        if (sessionId == null || sessionId.isEmpty())
        {
            return 0;
        }
        CerebraSession session = new CerebraSession();
        session.setSessionId(sessionId);
        session.setUserId(userId);
        session.setStatus(status);
        session.setConnectionType(connectionType);
        return sessionMapper.upsertSession(session);
    }

    @Override
    public int closeSession(String sessionId)
    {
        if (sessionId == null || sessionId.isEmpty())
        {
            return 0;
        }
        return sessionMapper.updateSessionStatus(sessionId, "CLOSED");
    }

    @Override
    public List<CerebraSession> listSessions()
    {
        return sessionMapper.selectSessionList();
    }

    @Override
    public List<CerebraEventTrace> listTraces(String sessionId, Integer limit)
    {
        int safeLimit = limit == null || limit <= 0 ? 200 : Math.min(limit, 1000);
        return eventTraceMapper.selectEventTraceList(sessionId, safeLimit);
    }

    @Override
    public AjaxResult listModules()
    {
        return AjaxResult.success(activeModules);
    }

    @Override
    public AjaxResult switchModule(String role, String module)
    {
        if (role == null || role.isEmpty() || module == null || module.isEmpty())
        {
            return AjaxResult.error("role 和 module 不能为空");
        }
        activeModules.put(role, module);
        appendTrace("module-admin", "MODULE_SWITCH", JSONObject.of("role", role, "module", module), 1L, "ruoyi-cerebra");
        return AjaxResult.success("切换成功", activeModules);
    }

    @Override
    public String buildWsPath()
    {
        return properties.getWsPath() == null || properties.getWsPath().isEmpty() ? "/cerebra/ws" : properties.getWsPath();
    }

    private String ensureSessionId(CerebraQueryRequest request)
    {
        if (request.getSessionId() != null && !request.getSessionId().isEmpty())
        {
            return request.getSessionId();
        }
        String sessionId = "s_" + UUID.randomUUID();
        request.setSessionId(sessionId);
        return sessionId;
    }

    private String extractReply(AjaxResult result)
    {
        if (result == null)
        {
            return "";
        }
        Object dataObj = result.get("data");
        if (dataObj instanceof JSONObject)
        {
            return ((JSONObject) dataObj).getString("reply");
        }
        if (dataObj instanceof Map)
        {
            Object reply = ((Map<?, ?>) dataObj).get("reply");
            return reply == null ? "" : String.valueOf(reply);
        }
        return "";
    }

    private void emit(Consumer<JSONObject> consumer, String sessionId, String eventType, JSONObject payload, Long latencyMs)
    {
        JSONObject wrapper = new JSONObject();
        wrapper.put("eventType", eventType);
        wrapper.put("sessionId", sessionId);
        wrapper.put("timestamp", System.currentTimeMillis());
        wrapper.put("payload", payload);
        wrapper.put("latencyMs", latencyMs);
        appendTrace(sessionId, eventType, payload, latencyMs, "ruoyi-cerebra");
        consumer.accept(wrapper);
    }

    private void appendTrace(String sessionId, String eventType, JSONObject payload, Long latencyMs, String source)
    {
        CerebraEventTrace trace = new CerebraEventTrace();
        trace.setSessionId(sessionId);
        trace.setEventType(eventType);
        trace.setPayload(payload == null ? "{}" : JSON.toJSONString(payload));
        trace.setLatencyMs(latencyMs);
        trace.setSource(source);
        eventTraceMapper.insertEventTrace(trace);
    }

    private String streamFromPython(String query, String sessionId, String userId, Consumer<JSONObject> eventConsumer)
    {
        try
        {
            String streamUrl = properties.getBaseUrl() + properties.getStreamPath()
                    + "?query=" + URLEncoder.encode(query, StandardCharsets.UTF_8)
                    + "&session_id=" + URLEncoder.encode(sessionId, StandardCharsets.UTF_8)
                    + "&user_id=" + URLEncoder.encode(userId == null ? "" : userId, StandardCharsets.UTF_8);

            HttpRequest req = HttpRequest.newBuilder()
                    .uri(URI.create(streamUrl))
                    .timeout(Duration.ofMillis(properties.getTimeoutMs()))
                    .header("Accept", "text/event-stream")
                    .GET()
                    .build();

            HttpResponse<java.util.stream.Stream<String>> resp = client.send(req, HttpResponse.BodyHandlers.ofLines());
            String currentEvent = "MESSAGE";
            String reply = "";

            for (String line : (Iterable<String>) resp.body()::iterator)
            {
                if (line == null || line.isEmpty())
                {
                    continue;
                }
                if (line.startsWith("event:"))
                {
                    currentEvent = line.substring(6).trim();
                    continue;
                }
                if (line.startsWith("data:"))
                {
                    String data = line.substring("data:".length()).trim();
                    JSONObject payload;
                    try
                    {
                        payload = JSON.parseObject(data);
                    }
                    catch (Exception parseEx)
                    {
                        payload = JSONObject.of("raw", data);
                    }

                    emit(eventConsumer, sessionId, currentEvent, payload, 5L);
                    if ("BRAIN_OUTPUT".equalsIgnoreCase(currentEvent) || "result".equalsIgnoreCase(currentEvent))
                    {
                        String maybeReply = payload.getString("reply");
                        if (maybeReply != null)
                        {
                            reply = maybeReply;
                        }
                    }
                }
            }
            return reply;
        }
        catch (Exception e)
        {
            log.error("流式调用 cerebra python 失败", e);
            appendTrace(sessionId, "ERROR", JSONObject.of("message", e.getMessage()), null, "ruoyi-cerebra");
            emit(eventConsumer, sessionId, "ERROR", JSONObject.of("message", "流式调用失败: " + e.getMessage()), null);
            return "";
        }
    }
}
