import { api } from './client'

export const adminApi = {
  overview: async () => (await api.get('/admin/overview/')).data,
  list: async (section, params = {}) => (await api.get(`/admin/${section}/`, { params })).data,
  updateUser: async (id, payload) => (await api.patch(`/admin/users/${id}/`, payload)).data,\n  updateSubscription: async (id, payload) => (await api.patch(`/admin/subscriptions/${id}/`, payload)).data,
  deleteRecord: async (section, id) => api.delete(`/admin/${section}/${id}/`),
  updateSettings: async (payload) => (await api.patch('/admin/settings/', payload)).data,
}
