package com.ruoyi.cerebra.mapper;

import java.util.List;
import org.apache.ibatis.annotations.Param;
import com.ruoyi.cerebra.domain.CerebraSession;

public interface CerebraSessionMapper
{
    int upsertSession(CerebraSession session);

    int updateSessionStatus(@Param("sessionId") String sessionId, @Param("status") String status);

    List<CerebraSession> selectSessionList();
}
