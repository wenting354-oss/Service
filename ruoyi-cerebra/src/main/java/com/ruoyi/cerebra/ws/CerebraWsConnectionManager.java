package com.ruoyi.cerebra.ws;

import java.io.IOException;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.CopyOnWriteArraySet;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Component;
import org.springframework.web.socket.TextMessage;
import org.springframework.web.socket.WebSocketSession;

import com.alibaba.fastjson2.JSONObject;

@Component
public class CerebraWsConnectionManager
{
    private static final Logger log = LoggerFactory.getLogger(CerebraWsConnectionManager.class);

    private final ConcurrentHashMap<String, CopyOnWriteArraySet<WebSocketSession>> sessionConnections = new ConcurrentHashMap<>();

    public void register(String businessSessionId, WebSocketSession webSocketSession)
    {
        sessionConnections.computeIfAbsent(businessSessionId, key -> new CopyOnWriteArraySet<>()).add(webSocketSession);
    }

    public void unregister(String businessSessionId, WebSocketSession webSocketSession)
    {
        Set<WebSocketSession> set = sessionConnections.get(businessSessionId);
        if (set == null)
        {
            return;
        }
        set.remove(webSocketSession);
        if (set.isEmpty())
        {
            sessionConnections.remove(businessSessionId);
        }
    }

    public void sendToSession(String businessSessionId, JSONObject event)
    {
        Set<WebSocketSession> set = sessionConnections.get(businessSessionId);
        if (set == null)
        {
            return;
        }
        TextMessage message = new TextMessage(event.toJSONString());
        for (WebSocketSession ws : set)
        {
            try
            {
                if (ws.isOpen())
                {
                    ws.sendMessage(message);
                }
            }
            catch (IOException e)
            {
                log.warn("发送 WS 消息失败: {}", e.getMessage());
            }
        }
    }

    public int activeConnectionCount()
    {
        return sessionConnections.values().stream().mapToInt(Set::size).sum();
    }
}
