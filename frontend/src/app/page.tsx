'use client'

import { useState, useCallback, useRef } from 'react'
import { Upload, FileText, MessageSquare, Send, Loader2, FileCheck, X, Star } from 'lucide-react'
import axios from 'axios'

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

interface Document {
  id: string
  filename: string
  status: string
  chunk_count?: number
}

interface Message {
  role: 'user' | 'assistant'
  content: string
  sources?: any[]
}

export default function Home() {
  const [documents, setDocuments] = useState<Document[]>([])
  const [selectedDoc, setSelectedDoc] = useState<Document | null>(null)
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [isUploading, setIsUploading] = useState(false)
  const [showFeedback, setShowFeedback] = useState(false)
  const [lastAnswer, setLastAnswer] = useState('')
  const fileInputRef = useRef<HTMLInputElement>(null)

  const handleFileUpload = async (file: File) => {
    if (!file) return

    setIsUploading(true)
    const formData = new FormData()
    formData.append('file', file)

    try {
      const response = await axios.post(`${API_URL}/api/v1/documents/upload`, formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      })

      const newDoc: Document = {
        id: response.data.document_id,
        filename: response.data.filename,
        status: 'processing',
      }

      setDocuments((prev) => [...prev, newDoc])
      
      // Poll for document status
      pollDocumentStatus(newDoc.id)
    } catch (error: any) {
      console.error('Upload failed:', error)
      alert(`Upload failed: ${error.response?.data?.detail || error.message}`)
    } finally {
      setIsUploading(false)
    }
  }

  const pollDocumentStatus = async (docId: string) => {
    const maxAttempts = 30
    let attempts = 0

    const poll = setInterval(async () => {
      try {
        const response = await axios.get(`${API_URL}/api/v1/documents/${docId}`)
        const doc = response.data

        setDocuments((prev) =>
          prev.map((d) => (d.id === docId ? { ...d, status: doc.status, chunk_count: doc.chunk_count } : d))
        )

        if (doc.status === 'processed' || doc.status === 'failed' || attempts >= maxAttempts) {
          clearInterval(poll)
        }

        attempts++
      } catch (error) {
        clearInterval(poll)
      }
    }, 2000)
  }

  const handleSendMessage = async () => {
    if (!input.trim() || !selectedDoc || isLoading) return

    const userMessage: Message = { role: 'user', content: input }
    setMessages((prev) => [...prev, userMessage])
    setInput('')
    setIsLoading(true)

    try {
      const response = await axios.post(`${API_URL}/api/v1/chat/`, {
        document_id: selectedDoc.id,
        question: input,
      })

      const assistantMessage: Message = {
        role: 'assistant',
        content: response.data.answer,
        sources: response.data.sources,
      }

      setMessages((prev) => [...prev, assistantMessage])
      setLastAnswer(response.data.answer)
      setShowFeedback(true)
    } catch (error: any) {
      const errorMessage: Message = {
        role: 'assistant',
        content: `Xatolik: ${error.response?.data?.detail || error.message}`,
      }
      setMessages((prev) => [...prev, errorMessage])
    } finally {
      setIsLoading(false)
    }
  }

  const handleFeedback = async (rating: number) => {
    if (!selectedDoc) return

    try {
      await axios.post(`${API_URL}/api/v1/chat/feedback`, {
        document_id: selectedDoc.id,
        question: messages[messages.length - 2]?.content || '',
        answer: lastAnswer,
        rating,
      })
      setShowFeedback(false)
    } catch (error) {
      console.error('Feedback submission failed:', error)
    }
  }

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    const file = e.dataTransfer.files[0]
    if (file) {
      handleFileUpload(file)
    }
  }, [])

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault()
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100">
      {/* Header */}
      <header className="bg-white shadow-sm border-b">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <FileText className="w-8 h-8 text-primary-600" />
              <h1 className="text-2xl font-bold text-gray-900">PDF Chat AI</h1>
            </div>
            <div className="text-sm text-gray-600">
              10 Advanced AI Algorithms
            </div>
          </div>
        </div>
      </header>

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Sidebar - Document List */}
          <div className="lg:col-span-1">
            <div className="bg-white rounded-lg shadow-md p-6">
              <h2 className="text-lg font-semibold mb-4 flex items-center">
                <FileText className="w-5 h-5 mr-2" />
                Hujjatlar
              </h2>

              {/* Upload Area */}
              <div
                onDrop={handleDrop}
                onDragOver={handleDragOver}
                onClick={() => fileInputRef.current?.click()}
                className="border-2 border-dashed border-gray-300 rounded-lg p-6 mb-4 text-center cursor-pointer hover:border-primary-500 transition-colors"
              >
                <input
                  ref={fileInputRef}
                  type="file"
                  accept=".pdf,.docx,.doc,.txt,.zip"
                  onChange={(e) => e.target.files?.[0] && handleFileUpload(e.target.files[0])}
                  className="hidden"
                />
                {isUploading ? (
                  <Loader2 className="w-8 h-8 animate-spin text-primary-600 mx-auto" />
                ) : (
                  <>
                    <Upload className="w-8 h-8 text-gray-400 mx-auto mb-2" />
                    <p className="text-sm text-gray-600">
                      Fayl yuklash uchun bosing yoki sudrab oling
                    </p>
                    <p className="text-xs text-gray-500 mt-1">
                      PDF, DOCX, TXT, ZIP
                    </p>
                  </>
                )}
              </div>

              {/* Document List */}
              <div className="space-y-2 max-h-96 overflow-y-auto">
                {documents.length === 0 ? (
                  <p className="text-sm text-gray-500 text-center py-4">
                    Hujjat yuklanmagan
                  </p>
                ) : (
                  documents.map((doc) => (
                    <div
                      key={doc.id}
                      onClick={() => setSelectedDoc(doc)}
                      className={`p-3 rounded-lg cursor-pointer transition-colors ${
                        selectedDoc?.id === doc.id
                          ? 'bg-primary-100 border-primary-500'
                          : 'bg-gray-50 hover:bg-gray-100 border-transparent'
                      } border-2`}
                    >
                      <div className="flex items-start justify-between">
                        <div className="flex-1 min-w-0">
                          <p className="text-sm font-medium text-gray-900 truncate">
                            {doc.filename}
                          </p>
                          <p className="text-xs text-gray-500 mt-1">
                            {doc.status === 'processing' && (
                              <span className="flex items-center">
                                <Loader2 className="w-3 h-3 animate-spin mr-1" />
                                Ishlanmoqda...
                              </span>
                            )}
                            {doc.status === 'processed' && (
                              <span className="flex items-center text-green-600">
                                <FileCheck className="w-3 h-3 mr-1" />
                                Tayyor ({doc.chunk_count} bo'lak)
                              </span>
                            )}
                            {doc.status === 'failed' && (
                              <span className="text-red-600">Xatolik</span>
                            )}
                          </p>
                        </div>
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>

            {/* Features */}
            <div className="bg-white rounded-lg shadow-md p-6 mt-6">
              <h3 className="font-semibold mb-3 text-sm">Algoritm Features:</h3>
              <ul className="space-y-2 text-xs text-gray-600">
                <li>✓ Universal Document Ingestion</li>
                <li>✓ Hierarchical Chunking</li>
                <li>✓ Metadata-Aware Embedding</li>
                <li>✓ Large-Scale Vector Indexing</li>
                <li>✓ Semantic Query Understanding</li>
                <li>✓ Hybrid Retrieval (RAG 2.0)</li>
                <li>✓ Cross-Encoder Re-Ranking</li>
                <li>✓ Long-Document Reasoning</li>
                <li>✓ Self-Healing Code</li>
                <li>✓ Continuous Self-Learning</li>
              </ul>
            </div>
          </div>

          {/* Main Chat Area */}
          <div className="lg:col-span-2">
            <div className="bg-white rounded-lg shadow-md h-[calc(100vh-12rem)] flex flex-col">
              {/* Chat Header */}
              <div className="border-b px-6 py-4">
                <h2 className="text-lg font-semibold flex items-center">
                  <MessageSquare className="w-5 h-5 mr-2" />
                  {selectedDoc ? selectedDoc.filename : "Hujjat tanlang"}
                </h2>
                {selectedDoc && (
                  <p className="text-sm text-gray-600 mt-1">
                    Hujjat bilan suhbatlashing - har qanday savol bering
                  </p>
                )}
              </div>

              {/* Messages */}
              <div className="flex-1 overflow-y-auto p-6 space-y-4">
                {!selectedDoc ? (
                  <div className="text-center py-12">
                    <FileText className="w-16 h-16 text-gray-300 mx-auto mb-4" />
                    <p className="text-gray-500">
                      Suhbatni boshlash uchun hujjat yuklang va tanlang
                    </p>
                  </div>
                ) : messages.length === 0 ? (
                  <div className="text-center py-12">
                    <MessageSquare className="w-16 h-16 text-gray-300 mx-auto mb-4" />
                    <p className="text-gray-500 mb-4">
                      Savolingizni yozing:
                    </p>
                    <div className="text-sm text-gray-400 space-y-2">
                      <p>• "Bu hujjat nima haqida?"</p>
                      <p>• "5-betda nima yozilgan?"</p>
                      <p>• "Asosiy xulosalar qanday?"</p>
                    </div>
                  </div>
                ) : (
                  messages.map((message, index) => (
                    <div
                      key={index}
                      className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}
                    >
                      <div
                        className={`max-w-3xl rounded-lg px-4 py-3 ${
                          message.role === 'user'
                            ? 'bg-primary-600 text-white'
                            : 'bg-gray-100 text-gray-900'
                        }`}
                      >
                        <p className="whitespace-pre-wrap">{message.content}</p>
                        {message.sources && message.sources.length > 0 && (
                          <div className="mt-3 pt-3 border-t border-gray-300">
                            <p className="text-xs font-semibold mb-2">Manbalar:</p>
                            {message.sources.map((source, idx) => (
                              <div key={idx} className="text-xs mb-1">
                                {source.page && <span className="font-medium">Bet {source.page}</span>}
                                {source.section && <span className="ml-2">- {source.section}</span>}
                              </div>
                            ))}
                          </div>
                        )}
                      </div>
                    </div>
                  ))
                )}
                {isLoading && (
                  <div className="flex justify-start">
                    <div className="bg-gray-100 rounded-lg px-4 py-3">
                      <Loader2 className="w-5 h-5 animate-spin text-primary-600" />
                    </div>
                  </div>
                )}
              </div>

              {/* Feedback */}
              {showFeedback && (
                <div className="border-t px-6 py-3 bg-gray-50">
                  <p className="text-sm text-gray-700 mb-2">Javob yoqdimi?</p>
                  <div className="flex space-x-2">
                    {[1, 2, 3, 4, 5].map((rating) => (
                      <button
                        key={rating}
                        onClick={() => handleFeedback(rating)}
                        className="p-2 hover:bg-yellow-100 rounded transition-colors"
                      >
                        <Star className="w-5 h-5 text-yellow-500" />
                      </button>
                    ))}
                    <button
                      onClick={() => setShowFeedback(false)}
                      className="ml-auto p-2 hover:bg-gray-200 rounded"
                    >
                      <X className="w-5 h-5" />
                    </button>
                  </div>
                </div>
              )}

              {/* Input Area */}
              <div className="border-t px-6 py-4">
                <div className="flex space-x-2">
                  <input
                    type="text"
                    value={input}
                    onChange={(e) => setInput(e.target.value)}
                    onKeyPress={(e) => e.key === 'Enter' && handleSendMessage()}
                    placeholder={selectedDoc ? "Savolingizni yozing..." : "Avval hujjat tanlang"}
                    disabled={!selectedDoc || isLoading}
                    className="flex-1 px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500 disabled:bg-gray-100"
                  />
                  <button
                    onClick={handleSendMessage}
                    disabled={!selectedDoc || !input.trim() || isLoading}
                    className="px-6 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 disabled:bg-gray-300 disabled:cursor-not-allowed transition-colors flex items-center"
                  >
                    {isLoading ? (
                      <Loader2 className="w-5 h-5 animate-spin" />
                    ) : (
                      <>
                        <Send className="w-5 h-5 mr-2" />
                        Yuborish
                      </>
                    )}
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
