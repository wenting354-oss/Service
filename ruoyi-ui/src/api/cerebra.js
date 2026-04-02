import request from '@/utils/request'

// Cerebra 同步问答
export function queryCerebra(data) {
  return request({
    url: '/cerebra/query',
    method: 'post',
    data
  })
}

// Cerebra 服务状态检查
export function getCerebraStatus() {
  return request({
    url: '/cerebra/status',
    method: 'get'
  })
}

export function getCerebraWsUrl() {
  return request({
    url: '/cerebra/ws/url',
    method: 'get'
  })
}

export function listCerebraSessions() {
  return request({
    url: '/cerebra/sessions',
    method: 'get'
  })
}

export function closeCerebraSession(sessionId) {
  return request({
    url: '/cerebra/sessions/close',
    method: 'post',
    params: { sessionId }
  })
}

export function listCerebraTraces(params) {
  return request({
    url: '/cerebra/traces',
    method: 'get',
    params
  })
}

export function listCerebraModules() {
  return request({
    url: '/cerebra/modules',
    method: 'get'
  })
}

export function switchCerebraModule(data) {
  return request({
    url: '/cerebra/modules/switch',
    method: 'post',
    data
  })
}
