package com.ruoyi.cerebra.mapper;

import java.util.List;
import org.apache.ibatis.annotations.Param;
import com.ruoyi.cerebra.domain.CerebraEventTrace;

public interface CerebraEventTraceMapper
{
    int insertEventTrace(CerebraEventTrace trace);

    List<CerebraEventTrace> selectEventTraceList(@Param("sessionId") String sessionId, @Param("limit") Integer limit);
}
