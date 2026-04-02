package com.ruoyi.cerebra.config;

import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.stereotype.Component;

@Component
@ConfigurationProperties(prefix = "cerebra")
public class CerebraProperties
{
    private String baseUrl;
    private String queryPath;
    private String streamPath;
    private String wsPath;
    private Long timeoutMs;

    public String getBaseUrl()
    {
        return baseUrl;
    }

    public void setBaseUrl(String baseUrl)
    {
        this.baseUrl = baseUrl;
    }

    public String getQueryPath()
    {
        return queryPath;
    }

    public void setQueryPath(String queryPath)
    {
        this.queryPath = queryPath;
    }

    public String getStreamPath()
    {
        return streamPath;
    }

    public void setStreamPath(String streamPath)
    {
        this.streamPath = streamPath;
    }

    public Long getTimeoutMs()
    {
        return timeoutMs;
    }

    public void setTimeoutMs(Long timeoutMs)
    {
        this.timeoutMs = timeoutMs;
    }

    public String getWsPath()
    {
        return wsPath;
    }

    public void setWsPath(String wsPath)
    {
        this.wsPath = wsPath;
    }
}
