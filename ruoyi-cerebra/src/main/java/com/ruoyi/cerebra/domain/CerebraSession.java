package com.ruoyi.cerebra.domain;

import com.ruoyi.common.core.domain.BaseEntity;

public class CerebraSession extends BaseEntity
{
    private static final long serialVersionUID = 1L;

    private String sessionId;
    private String userId;
    private String status;
    private String connectionType;
    private String connectedAt;
    private String lastActiveAt;
    private String closedAt;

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

    public String getStatus()
    {
        return status;
    }

    public void setStatus(String status)
    {
        this.status = status;
    }

    public String getConnectionType()
    {
        return connectionType;
    }

    public void setConnectionType(String connectionType)
    {
        this.connectionType = connectionType;
    }

    public String getConnectedAt()
    {
        return connectedAt;
    }

    public void setConnectedAt(String connectedAt)
    {
        this.connectedAt = connectedAt;
    }

    public String getLastActiveAt()
    {
        return lastActiveAt;
    }

    public void setLastActiveAt(String lastActiveAt)
    {
        this.lastActiveAt = lastActiveAt;
    }

    public String getClosedAt()
    {
        return closedAt;
    }

    public void setClosedAt(String closedAt)
    {
        this.closedAt = closedAt;
    }
}
