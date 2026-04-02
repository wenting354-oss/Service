package com.ruoyi.cerebra.mapper;

import java.util.List;
import com.ruoyi.cerebra.domain.CerebraBizLog;

public interface CerebraBizLogMapper
{
    int insertCerebraBizLog(CerebraBizLog bizLog);

    List<CerebraBizLog> selectCerebraBizLogList(CerebraBizLog bizLog);
}
