<template>
  <div class="app-container">
    <el-row :gutter="10" class="mb8">
      <el-col :span="1.5">
        <el-button type="primary" size="mini" icon="el-icon-refresh" @click="loadData">刷新</el-button>
      </el-col>
    </el-row>

    <el-table v-loading="loading" :data="sessionList">
      <el-table-column label="会话ID" prop="sessionId" min-width="260" />
      <el-table-column label="用户ID" prop="userId" min-width="120" />
      <el-table-column label="状态" prop="status" width="120" />
      <el-table-column label="连接类型" prop="connectionType" width="120" />
      <el-table-column label="连接时间" prop="connectedAt" min-width="160" />
      <el-table-column label="最近活跃" prop="lastActiveAt" min-width="160" />
      <el-table-column label="关闭时间" prop="closedAt" min-width="160" />
      <el-table-column label="操作" width="120">
        <template slot-scope="scope">
          <el-button
            size="mini"
            type="text"
            @click="handleClose(scope.row)"
            v-hasPermi="['cerebra:session:close']"
          >关闭</el-button>
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script>
import { listCerebraSessions, closeCerebraSession } from '@/api/cerebra'

export default {
  name: 'CerebraSession',
  data() {
    return {
      loading: false,
      sessionList: []
    }
  },
  created() {
    this.loadData()
  },
  methods: {
    loadData() {
      this.loading = true
      listCerebraSessions().then((res) => {
        this.sessionList = res.data || []
      }).finally(() => {
        this.loading = false
      })
    },
    handleClose(row) {
      this.$modal.confirm('确认关闭该会话吗？').then(() => {
        return closeCerebraSession(row.sessionId)
      }).then(() => {
        this.$modal.msgSuccess('会话已关闭')
        this.loadData()
      }).catch(() => {})
    }
  }
}
</script>
