import { Navigate, Route, Routes } from 'react-router-dom'

import { ChatLayout } from '@/components/ChatLayout'
import { ProtectedRoute } from '@/components/ProtectedRoute'
import { ChatEmptyPage } from '@/pages/ChatEmptyPage'
import { ChatPage } from '@/pages/ChatPage'
import { LoginPage } from '@/pages/LoginPage'

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route
        element={
          <ProtectedRoute>
            <ChatLayout />
          </ProtectedRoute>
        }
      >
        <Route path="/" element={<ChatEmptyPage />} />
        <Route path="/chat/:threadId" element={<ChatPage />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
