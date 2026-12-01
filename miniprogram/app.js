try {
  require('@tencent-ai/workbuddy-analytics').init({ applicationId: '__WORKBUDDY_APPLICATION_ID__' });
} catch (_) {}

App({
  globalData: {
    appName: '星拍 StarPick',
  },

  onLaunch() {
    // 登录态由 utils/api.js 统一处理：401 时清理令牌并提示重新登录
  },
});
