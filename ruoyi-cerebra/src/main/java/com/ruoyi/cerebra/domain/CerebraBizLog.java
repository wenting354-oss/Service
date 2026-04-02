package com.ruoyi.cerebra.domain;

import com.ruoyi.common.core.domain.BaseEntity;

public class CerebraBizLog extends BaseEntity
{
    private static final long serialVersionUID = 1L;

    private Long id;
    private String sessionId;
    private String userId;
    private String queryText;
    private String replyText;
    private String source;

    public Long getId()
    {
        return id;
    }

    public void setId(Long id)
    {
        this.id = id;
    }

    public String getSessionId()
    {
        return sessionId;
    }

    public void setSessionId(String sessionId)
    {
        this.sessionId = sessionId;
    }

    public String getUserId()
    {
        return userId;
    }

    public void setUserId(String userId)
    {
        this.userId = userId;
    }

    public String getQueryText()
    {
        return queryText;
    }

    public void setQueryText(String queryText)
    {
        this.queryText = queryText;
    }

    public String getReplyText()
    {
        return replyText;
    }

    public void setReplyText(String replyText)
    {
        this.replyText = replyText;
    }

    public String getSource()
    {
        return source;
    }

    public void setSource(String source)
    {
        this.source = source;
    }
}
