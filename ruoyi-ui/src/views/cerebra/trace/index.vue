<template>
  <div class="app-container">
    <el-form :inline="true" size="small">
      <el-form-item label="会话ID">
        <el-input v-model="query.sessionId" placeholder="请输入会话ID" style="width: 320px" />
      </el-form-item>
      <el-form-item label="数量">
        <el-input-number v-model="query.limit" :min="10" :max="1000" :step="10" />
      </el-form-item>
      <el-form-item>
        <el-button type="primary" icon="el-icon-search" @click="loadData">查询</el-button>
      </el-form-item>
    </el-form>

    <el-table v-loading="loading" :data="traceList">
      <el-table-column label="ID" prop="id" width="100" />
      <el-table-column label="事件" prop="eventType" width="180" />
      <el-table-column label="时延(ms)" prop="latencyMs" width="120" />
      <el-table-column label="来源" prop="source" width="140" />
      <el-table-column label="时间" prop="createTime" width="180" />
      <el-table-column label="Payload" min-width="460">
        <template slot-scope="scope">
          <pre class="payload-pre">{{ scope.row.payload }}</pre>
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script>
import { listCerebraTraces } from '@/api/cerebra'

export default {
  name: 'CerebraTrace',
  data() {
    return {
      loading: false,
      query: {
        sessionId: '',
        limit: 200
      },
      traceList: []
    }
  },
  methods: {
    loadData() {
      if (!this.query.sessionId) {
        this.$message.warning('请先输入会话ID')
        return
      }
      this.loading = true
      listCerebraTraces(this.query).then((res) => {
        this.traceList = res.data || []
      }).finally(() => {
        this.loading = false
      })
    }
  }
}
</script>

<style scoped>
.payload-pre {
  margin: 0;
  max-height: 120px;
  overflow: auto;
  white-space: pre-wrap;
  word-break: break-word;
}
</style>
