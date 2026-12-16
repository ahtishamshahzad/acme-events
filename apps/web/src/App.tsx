import { Button, Card, Chip } from '@heroui/react'
import { useState } from 'react'

type ApiStatus = 'unknown' | 'checking' | 'ok' | 'down'

/**
 * Temporary start page (Phase 6A): proves HeroUI styling works and that the
 * Vite proxy reaches FastAPI. Replaced by real routes in Phase 6B.
 */
export default function App() {
  const [status, setStatus] = useState<ApiStatus>('unknown')

  async function checkApi() {
    setStatus('checking')
    try {
      // "/api/health" is proxied by Vite to http://127.0.0.1:8000/health
      const response = await fetch('/api/health')
      setStatus(response.ok ? 'ok' : 'down')
    } catch {
      setStatus('down')
    }
  }

  return (
    <main className="mx-auto flex min-h-screen max-w-xl items-center p-6">
      <Card className="w-full">
        <Card.Header>
          <Card.Title>Acme Events</Card.Title>
          <Card.Description>
            Vite + React + HeroUI v3 frontend for the Corporate Event Management API.
          </Card.Description>
        </Card.Header>
        <Card.Content className="flex items-center gap-3">
          <span>API status:</span>
          <Chip color={status === 'ok' ? 'success' : status === 'down' ? 'danger' : 'default'}>
            {status}
          </Chip>
        </Card.Content>
        <Card.Footer>
          <Button variant="primary" isPending={status === 'checking'} onPress={checkApi}>
            Check API connection
          </Button>
        </Card.Footer>
      </Card>
    </main>
  )
}
