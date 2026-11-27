import { api } from './client'

export const adminApi = {
  overview: async () => (await api.get('/admin/overview/')).data,
  list: async (section, params = {}) => (await api.get(section === 'password-resets' ? '/account/admin/password-resets/' : `/admin/${section}/`, { params })).data,
  updateUser: async (id, payload) => (await api.patch(`/admin/users/${id}/`, payload)).data,
  banUser: async (id, payload) => (await api.patch(`/admin/users/${id}/ban/`, payload)).data,
  deleteUserWork: async (id) => (await api.delete(`/admin/users/${id}/work/`)).data,
  updateSubscription: async (id, payload) => (await api.patch(`/admin/subscriptions/${id}/`, payload)).data,
  reviewPayment: async (id, payload) => (await api.patch(`/admin/payments/${id}/`, payload)).data,
  reviewPasswordReset: async (id, payload) => (await api.patch(`/account/admin/password-resets/${id}/`, payload)).data,
  getPaymentProof: async (id) => (await api.get(`/admin/payments/${id}/proof/`, { responseType: "blob" })).data,
  paymentProofUrl: (id) => `/api/admin/payments/${id}/proof/`,
  deleteRecord: async (section, id) => api.delete(`/admin/${section}/${id}/`),
  updateSettings: async (payload) => (await api.patch('/admin/settings/', payload)).data,
}
