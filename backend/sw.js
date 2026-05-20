self.addEventListener('install', () => self.skipWaiting())
self.addEventListener('activate', async () => {
  await self.registration.unregister()
  const clients = await self.clients.matchAll({ includeUncontrolled: true })
  clients.forEach(client => client.navigate(client.url))
})
