package com.ruoyi.cerebra.ws;

import java.net.URI;
import java.net.URLDecoder;
import java.nio.charset.StandardCharsets;
import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Component;
import org.springframework.web.socket.CloseStatus;
import org.springframework.web.socket.TextMessage;
import org.springframework.web.socket.WebSocketSession;
import org.springframework.web.socket.handler.TextWebSocketHandler;

import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONObject;
import com.ruoyi.cerebra.domain.CerebraQueryRequest;
import com.ruoyi.cerebra.service.ICerebraGatewayService;

@Component
public class CerebraWsHandler extends TextWebSocketHandler
{
    private static final Logger log = LoggerFactory.getLogger(CerebraWsHandler.class);

    @Autowired
    private CerebraWsConnectionManager connectionManager;

    @Autowired
    private ICerebraGatewayService gatewayService;

    @Override
    public void afterConnectionEstablished(WebSocketSession session) throws Exception
    {
        Map<String, String> params = parseQuery(session.getUri());
        String sessionId = params.getOrDefault("sessionId", "s_" + UUID.randomUUID());
        String userId = params.getOrDefault("userId", "");
        session.getAttributes().put("sessionId", sessionId);
        session.getAttributes().put("userId", userId);

        gatewayService.touchSession(sessionId, userId, "OPEN", "WS");
        connectionManager.register(sessionId, session);

        JSONObject connected = new JSONObject();
        connected.put("eventType", "WS_CONNECTED");
        connected.put("sessionId", sessionId);
        connected.put("payload", JSONObject.of("message", "ws connected"));
        connectionManager.sendToSession(sessionId, connected);
    }

    @Override
    protected void handleTextMessage(WebSocketSession session, TextMessage message)
    {
        String sessionId = String.valueOf(session.getAttributes().getOrDefault("sessionId", ""));
        String userId = String.valueOf(session.getAttributes().getOrDefault("userId", ""));

        JSONObject payload;
        try
        {
            payload = JSON.parseObject(message.getPayload());
        }
        catch (Exception ex)
        {
            connectionManager.sendToSession(sessionId, JSONObject.of(
                    "eventType", "ERROR",
                    "sessionId", sessionId,
                    "payload", JSONObject.of("message", "无效JSON消息")
            ));
            return;
        }
        String type = payload.getString("type");

        if (type == null || type.isEmpty())
        {
            connectionManager.sendToSession(sessionId, JSONObject.of(
                    "eventType", "ERROR",
                    "sessionId", sessionId,
                    "payload", JSONObject.of("message", "消息缺少 type 字段")
            ));
            return;
        }

        if ("ping".equalsIgnoreCase(type))
        {
            gatewayService.touchSession(sessionId, userId, "ACTIVE", "WS");
            connectionManager.sendToSession(sessionId, JSONObject.of(
                    "eventType", "PONG",
                    "sessionId", sessionId,
                    "payload", JSONObject.of("ts", System.currentTimeMillis())
            ));
            return;
        }

        if ("close".equalsIgnoreCase(type))
        {
            gatewayService.closeSession(sessionId);
            connectionManager.sendToSession(sessionId, JSONObject.of(
                    "eventType", "SESSION_CLOSED",
                    "sessionId", sessionId,
                    "payload", JSONObject.of("message", "会话已关闭")
            ));
            return;
        }

        if ("query".equalsIgnoreCase(type))
        {
            CerebraQueryRequest req = new CerebraQueryRequest();
            req.setQuery(payload.getString("query"));
            req.setSessionId(sessionId);
            req.setUserId(userId);
            gatewayService.streamQuery(req, event -> connectionManager.sendToSession(sessionId, event));
        }
    }

    @Override
    public void handleTransportError(WebSocketSession session, Throwable exception) throws Exception
    {
        log.warn("WS 连接异常: {}", exception.getMessage());
        String sessionId = String.valueOf(session.getAttributes().getOrDefault("sessionId", ""));
        gatewayService.closeSession(sessionId);
        connectionManager.unregister(sessionId, session);
    }

    @Override
    public void afterConnectionClosed(WebSocketSession session, CloseStatus status) throws Exception
    {
        String sessionId = String.valueOf(session.getAttributes().getOrDefault("sessionId", ""));
        gatewayService.closeSession(sessionId);
        connectionManager.unregister(sessionId, session);
    }

    private Map<String, String> parseQuery(URI uri)
    {
        Map<String, String> map = new HashMap<>();
        if (uri == null || uri.getQuery() == null || uri.getQuery().isEmpty())
        {
            return map;
        }
        String[] segments = uri.getQuery().split("&");
        for (String segment : segments)
        {
            String[] kv = segment.split("=", 2);
            if (kv.length == 2)
            {
                map.put(URLDecoder.decode(kv[0], StandardCharsets.UTF_8), URLDecoder.decode(kv[1], StandardCharsets.UTF_8));
            }
        }
        return map;
    }
}
