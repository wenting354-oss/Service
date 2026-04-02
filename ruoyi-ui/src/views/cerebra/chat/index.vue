<template>
  <div class="app-container">
    <el-row :gutter="16">
      <el-col :xs="24" :sm="24" :md="16" :lg="16">
        <el-card shadow="never" class="chat-card">
          <div slot="header" class="clearfix">
            <span>Brain-Cerebellum 实时交互</span>
            <el-tag style="float: right;" :type="wsConnected ? 'success' : 'info'">
              {{ wsConnected ? 'WS已连接' : 'WS未连接' }}
            </el-tag>
          </div>

          <div ref="chatWindow" class="chat-window">
            <div v-if="messageList.length === 0" class="empty-tip">请输入问题后点击发送，系统将实时返回事件流。</div>
            <div v-for="(item, idx) in messageList" :key="idx" class="msg-row" :class="item.role">
              <div class="msg-title">{{ item.role === 'user' ? '用户' : '系统' }} · {{ item.eventType }}</div>
              <div class="msg-content">{{ item.content }}</div>
              <div class="msg-time">{{ item.time }}</div>
            </div>
          </div>

          <el-form :inline="true" size="small" @submit.native.prevent>
            <el-form-item style="width: 100%">
              <el-input
                type="textarea"
                v-model.trim="form.query"
                :rows="4"
                maxlength="2000"
                show-word-limit
                placeholder="输入问题，Ctrl+Enter 发送"
                @keyup.ctrl.enter.native="handleSend"
              />
            </el-form-item>
            <el-row :gutter="8" style="width: 100%;">
              <el-col :span="14">
                <el-input v-model.trim="form.sessionId" placeholder="会话ID（可选）" />
              </el-col>
              <el-col :span="10" class="btn-wrap">
                <el-button type="primary" icon="el-icon-position" :disabled="!wsConnected" @click="handleSend" v-hasPermi="['cerebra:chat:query']">发送</el-button>
                <el-button icon="el-icon-refresh" @click="reconnectWs">重连</el-button>
                <el-button icon="el-icon-delete" @click="clearMessage">清空</el-button>
              </el-col>
            </el-row>
          </el-form>
        </el-card>
      </el-col>

      <el-col :xs="24" :sm="24" :md="8" :lg="8">
        <el-card shadow="never" class="event-card">
          <div slot="header">实时事件面板</div>
          <el-descriptions :column="1" border size="small">
            <el-descriptions-item label="会话ID">{{ currentSessionId || '-' }}</el-descriptions-item>
            <el-descriptions-item label="连接状态">{{ wsConnected ? '已连接' : '未连接' }}</el-descriptions-item>
            <el-descriptions-item label="总事件数">{{ eventList.length }}</el-descriptions-item>
          </el-descriptions>
          <div class="event-list">
            <div v-for="(event, idx) in eventList" :key="idx" class="event-item">
              <el-tag size="mini" type="warning">{{ event.eventType }}</el-tag>
              <span class="event-text">{{ event.text }}</span>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script>
import { getCerebraWsUrl } from '@/api/cerebra'

export default {
  name: 'CerebraChat',
  data() {
    return {
      ws: null,
      wsConnected: false,
      wsPath: '/cerebra/ws',
      pendingPayload: null,
      form: {
        query: '',
        sessionId: ''
      },
      currentSessionId: '',
      messageList: [],
      eventList: []
    }
  },
  created() {
    this.initWsPath()
  },
  beforeDestroy() {
    if (this.ws) {
      this.ws.close()
    }
  },
  methods: {
    initWsPath() {
      getCerebraWsUrl().then((res) => {
        this.wsPath = res.data || '/cerebra/ws'
      }).finally(() => {
        this.reconnectWs()
      })
    },
    makeSessionId() {
      return 's_' + new Date().getTime()
    },
    nowText() {
      const d = new Date()
      return [d.getHours(), d.getMinutes(), d.getSeconds()].map(v => String(v).padStart(2, '0')).join(':')
    },
    pushMessage(role, eventType, content) {
      this.messageList.push({ role, eventType, content, time: this.nowText() })
      this.$nextTick(() => {
        if (this.$refs.chatWindow) {
          this.$refs.chatWindow.scrollTop = this.$refs.chatWindow.scrollHeight
        }
      })
    },
    pushEvent(eventType, text) {
      this.eventList.unshift({ eventType, text })
      if (this.eventList.length > 200) {
        this.eventList.pop()
      }
    },
    sendPayload(payload) {
      if (!this.ws || this.ws.readyState !== WebSocket.OPEN) {
        this.$message.warning('WS 尚未连接，消息已暂存')
        this.pendingPayload = payload
        return
      }
      this.ws.send(JSON.stringify(payload))
    },
    buildWsUrl() {
      const protocol = window.location.protocol === 'https:' ? 'wss' : 'ws'
      const sessionIdRaw = this.currentSessionId || this.makeSessionId()
      const sessionId = encodeURIComponent(sessionIdRaw)
      this.currentSessionId = sessionIdRaw

      const targetPath = this.wsPath || '/cerebra/ws'
      if (/^wss?:\/\//i.test(targetPath)) {
        const absoluteUrl = new URL(targetPath)
        absoluteUrl.searchParams.set('sessionId', sessionIdRaw)
        return absoluteUrl.toString()
      }

      const normalizedPath = targetPath.startsWith('/') ? targetPath : ('/' + targetPath)
      const wsBase = (process.env.VUE_APP_WS_BASE_URL || '').trim()
      if (wsBase) {
        const base = wsBase.replace(/\/$/, '')
        return base + normalizedPath + '?sessionId=' + sessionId
      }
      return protocol + '://' + window.location.host + normalizedPath + '?sessionId=' + sessionId
    },
    reconnectWs() {
      if (this.ws) {
        this.ws.close()
        this.ws = null
      }
      const url = this.buildWsUrl()
      this.ws = new WebSocket(url)

      this.ws.onopen = () => {
        this.wsConnected = true
        this.pushEvent('WS_CONNECTED', '连接成功')
        if (this.pendingPayload) {
          this.ws.send(JSON.stringify(this.pendingPayload))
          this.pendingPayload = null
        }
      }
      this.ws.onclose = () => {
        this.wsConnected = false
        this.pushEvent('WS_CLOSED', '连接关闭')
      }
      this.ws.onerror = () => {
        this.wsConnected = false
        this.pushEvent('WS_ERROR', '连接异常')
      }
      this.ws.onmessage = (e) => {
        let data = {}
        try {
          data = JSON.parse(e.data || '{}')
        } catch (err) {
          this.pushEvent('PARSE_ERROR', '收到非JSON消息: ' + (e.data || ''))
          return
        }
        const eventType = data.eventType || 'UNKNOWN'
        const payload = data.payload || {}
        const text = payload.reply || payload.text || payload.token || payload.message || JSON.stringify(payload)
        this.pushEvent(eventType, text)
        this.pushMessage('assistant', eventType, text)
      }
    },
    handleSend() {
      if (!this.form.query) {
        this.$message.warning('请输入问题内容')
        return
      }
      if (!this.ws || !this.wsConnected) {
        this.$message.warning('WS 未连接，请先重连')
        return
      }
      if (this.form.sessionId) {
        this.currentSessionId = this.form.sessionId
      }
      const payload = {
        type: 'query',
        query: this.form.query
      }
      this.pushMessage('user', 'QUERY', this.form.query)

      if (this.form.sessionId && this.form.sessionId !== this.currentSessionId) {
        this.currentSessionId = this.form.sessionId
        this.pendingPayload = payload
        this.reconnectWs()
      } else {
        this.sendPayload(payload)
      }
      this.form.query = ''
    },
    clearMessage() {
      this.messageList = []
      this.eventList = []
    }
  }
}
</script>

<style scoped>
.chat-card {
  min-height: 680px;
}

.event-card {
  min-height: 680px;
}

.chat-window {
  height: 460px;
  overflow-y: auto;
  border: 1px solid #ebeef5;
  border-radius: 4px;
  background: #f8fafc;
  padding: 12px;
  margin-bottom: 12px;
}

.empty-tip {
  color: #909399;
  margin-top: 200px;
  text-align: center;
}

.msg-row {
  margin-bottom: 10px;
}

.msg-title {
  font-size: 12px;
  color: #909399;
  margin-bottom: 4px;
}

.msg-content {
  display: inline-block;
  max-width: 100%;
  padding: 8px 12px;
  border-radius: 6px;
  line-height: 1.6;
  white-space: pre-wrap;
  word-break: break-word;
  background: #f0f9eb;
}

.msg-row.user .msg-content {
  background: #ecf5ff;
}

.msg-time {
  margin-top: 4px;
  font-size: 12px;
  color: #c0c4cc;
}

.btn-wrap {
  text-align: right;
}

.event-list {
  margin-top: 12px;
  max-height: 480px;
  overflow-y: auto;
}

.event-item {
  margin-bottom: 8px;
}

.event-text {
  margin-left: 8px;
  font-size: 12px;
  color: #606266;
}
</style>
