package com.ruoyi.cerebra.config;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.context.annotation.Configuration;
import org.springframework.web.socket.config.annotation.EnableWebSocket;
import org.springframework.web.socket.config.annotation.WebSocketConfigurer;
import org.springframework.web.socket.config.annotation.WebSocketHandlerRegistry;

import com.ruoyi.cerebra.service.ICerebraGatewayService;
import com.ruoyi.cerebra.ws.CerebraWsHandler;

@Configuration
@EnableWebSocket
public class CerebraWebSocketConfig implements WebSocketConfigurer
{
    @Autowired
    private CerebraWsHandler cerebraWsHandler;

    @Autowired
    private ICerebraGatewayService gatewayService;

    @Override
    public void registerWebSocketHandlers(WebSocketHandlerRegistry registry)
    {
        registry.addHandler(cerebraWsHandler, gatewayService.buildWsPath()).setAllowedOrigins("*");
    }
}
