/**
 * 本地多端口联调：不同端口默认进入不同端，便于三端同时打开。
 *   8173 → 接单端 / 8174 → 商家端 / 8175 → 管理端
 * 其他端口（含生产）统一回落接单端。
 */
export const PORT_HOME = {
  8173: '/m/home',
  8174: '/merchant/dashboard',
  8175: '/admin/overview',
}

export function defaultHome() {
  if (typeof window === 'undefined') return '/m/home'
  return PORT_HOME[window.location.port] || '/m/home'
}

export default defaultHome
