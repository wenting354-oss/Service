<template>
  <div class="app-container">
    <el-card shadow="never">
      <div slot="header">模块切换</div>
      <el-form :inline="true" size="small">
        <el-form-item label="角色">
          <el-select v-model="form.role" style="width: 160px">
            <el-option label="asr" value="asr" />
            <el-option label="vl" value="vl" />
            <el-option label="policy" value="policy" />
            <el-option label="brain" value="brain" />
            <el-option label="tts" value="tts" />
          </el-select>
        </el-form-item>
        <el-form-item label="模块名">
          <el-input v-model="form.module" placeholder="请输入模块名" style="width: 260px" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleSwitch" v-hasPermi="['cerebra:module:switch']">切换</el-button>
          <el-button @click="loadData">刷新</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card shadow="never" style="margin-top: 12px;">
      <div slot="header">当前生效模块</div>
      <el-table :data="moduleRows">
        <el-table-column label="角色" prop="role" width="180" />
        <el-table-column label="模块" prop="module" min-width="240" />
      </el-table>
    </el-card>
  </div>
</template>

<script>
import { listCerebraModules, switchCerebraModule } from '@/api/cerebra'

export default {
  name: 'CerebraModule',
  data() {
    return {
      form: {
        role: 'brain',
        module: ''
      },
      moduleRows: []
    }
  },
  created() {
    this.loadData()
  },
  methods: {
    loadData() {
      listCerebraModules().then((res) => {
        const data = res.data || {}
        this.moduleRows = Object.keys(data).map(key => ({ role: key, module: data[key] }))
      })
    },
    handleSwitch() {
      if (!this.form.role || !this.form.module) {
        this.$message.warning('角色和模块名不能为空')
        return
      }
      switchCerebraModule(this.form).then(() => {
        this.$modal.msgSuccess('切换成功')
        this.loadData()
      })
    }
  }
}
</script>
