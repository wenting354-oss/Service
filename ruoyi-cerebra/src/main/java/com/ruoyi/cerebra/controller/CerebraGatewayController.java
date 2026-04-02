package com.ruoyi.cerebra.controller;

import java.io.IOException;
import java.io.PrintWriter;
import java.util.List;

import jakarta.servlet.http.HttpServletResponse;
import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONObject;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import com.ruoyi.common.core.domain.AjaxResult;
import com.ruoyi.cerebra.domain.CerebraEventTrace;
import com.ruoyi.cerebra.domain.CerebraQueryRequest;
import com.ruoyi.cerebra.domain.CerebraSession;
import com.ruoyi.cerebra.service.ICerebraGatewayService;

@RestController
@RequestMapping("/cerebra")
public class CerebraGatewayController
{
    @Autowired
    private ICerebraGatewayService cerebraGatewayService;

    @PostMapping("/query")
    public AjaxResult query(@RequestBody CerebraQueryRequest request)
    {
        return cerebraGatewayService.query(request);
    }

    @GetMapping("/query/stream")
    public void queryStream(@RequestParam("query") String query,
                            @RequestParam(value = "sessionId", required = false) String sessionId,
                            @RequestParam(value = "userId", required = false) String userId,
                            HttpServletResponse response) throws IOException
    {
        response.setContentType("text/event-stream;charset=UTF-8");
        response.setHeader("Cache-Control", "no-cache");
        response.setHeader("Connection", "keep-alive");

        PrintWriter out = response.getWriter();
        CerebraQueryRequest req = new CerebraQueryRequest();
        req.setQuery(query);
        req.setSessionId(sessionId);
        req.setUserId(userId);

        cerebraGatewayService.streamQuery(req, event -> {
            out.write("event: " + event.getString("eventType") + "\\n");
            out.write("data: " + JSON.toJSONString(event) + "\\n\\n");
            out.flush();
        });
    }

    @PostMapping("/internal/business-log")
    public AjaxResult saveBizLog(@RequestBody CerebraQueryRequest request)
    {
        int rows = cerebraGatewayService.saveBizLog(request, null, "cerebra-python-callback");
        return AjaxResult.success("保存成功", rows);
    }

    @GetMapping("/status")
    public AjaxResult status()
    {
        return AjaxResult.success("ruoyi-cerebra 服务运行中");
    }

    @GetMapping("/ws/url")
    public AjaxResult wsUrl()
    {
        return AjaxResult.success(cerebraGatewayService.buildWsPath());
    }

    @GetMapping("/sessions")
    public AjaxResult sessions()
    {
        List<CerebraSession> list = cerebraGatewayService.listSessions();
        return AjaxResult.success(list);
    }

    @PostMapping("/sessions/close")
    public AjaxResult closeSession(@RequestParam("sessionId") String sessionId)
    {
        int rows = cerebraGatewayService.closeSession(sessionId);
        return rows > 0 ? AjaxResult.success("会话已关闭") : AjaxResult.error("会话不存在或已关闭");
    }

    @GetMapping("/traces")
    public AjaxResult traces(@RequestParam("sessionId") String sessionId,
                             @RequestParam(value = "limit", required = false) Integer limit)
    {
        List<CerebraEventTrace> traces = cerebraGatewayService.listTraces(sessionId, limit);
        return AjaxResult.success(traces);
    }

    @GetMapping("/modules")
    public AjaxResult modules()
    {
        return cerebraGatewayService.listModules();
    }

    @PostMapping("/modules/switch")
    public AjaxResult switchModule(@RequestBody JSONObject payload)
    {
        return cerebraGatewayService.switchModule(payload.getString("role"), payload.getString("module"));
    }
}
