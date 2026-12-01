import { http } from '../client'

/**
 * 资金模块（wallet 应用挂载于 /api/v1/wallet/）
 * 路径与 backend/apps/wallet/urls.py 逐条对齐。
 */
const WALLET = '/wallet'

export const walletApi = {
  /** 余额、累计收益、待入账 */
  getWallet() {
    return http.get(`${WALLET}`)
  },

  /** 收支明细（分页） */
  getBills(params) {
    return http.get(`${WALLET}/transactions`, params)
  },

  /** 提现到支付宝（提现前需完成实名） */
  withdraw(data) {
    return http.post(`${WALLET}/withdrawals`, data, { skipRetry: true })
  },

  /** 我的提现记录 */
  getWithdrawals() {
    return http.get(`${WALLET}/withdrawals`)
  },
}

export default walletApi
