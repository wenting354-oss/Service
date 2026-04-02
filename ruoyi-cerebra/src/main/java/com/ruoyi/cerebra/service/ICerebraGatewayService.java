package com.ruoyi.cerebra.service;

import com.ruoyi.common.core.domain.AjaxResult;
import com.ruoyi.cerebra.domain.CerebraEventTrace;
import com.ruoyi.cerebra.domain.CerebraQueryRequest;
import com.ruoyi.cerebra.domain.CerebraSession;

import java.util.List;
import java.util.function.Consumer;
import com.alibaba.fastjson2.JSONObject;

public interface ICerebraGatewayService
{
    AjaxResult query(CerebraQueryRequest request);

    void streamQuery(CerebraQueryRequest request, Consumer<JSONObject> eventConsumer);

    int saveBizLog(CerebraQueryRequest request, String replyText, String source);

    int touchSession(String sessionId, String userId, String status, String connectionType);

    int closeSession(String sessionId);

    List<CerebraSession> listSessions();

    List<CerebraEventTrace> listTraces(String sessionId, Integer limit);

    AjaxResult listModules();

    AjaxResult switchModule(String role, String module);

    String buildWsPath();
}
