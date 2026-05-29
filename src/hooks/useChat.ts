import { useState, useCallback, useRef, useEffect } from "react"

export interface ChatMessage {
    id: string | number
    type: "user" | "ai"
    text: string
    source?: string
    confidence?: number
}

export function useChat() {
    const [messages, setMessages] = useState<ChatMessage[]>([])
    const [isTyping, setIsTyping] = useState(false)
    const [connected, setConnected] = useState(false)
    const wsRef = useRef<WebSocket | null>(null)

    // Load initial messages on mount
    useEffect(() => {
        if (typeof window !== "undefined") {
            const saved = localStorage.getItem("ksp_chat_history")
            if (saved) {
                try {
                    setMessages(JSON.parse(saved))
                } catch (e) {
                    console.error("Failed to parse chat history", e)
                }
            } else {
                setMessages([{
                    id: "init",
                    type: "ai",
                    text: "Welcome to KSP CrimeIQ. How can I assist with your investigation today?",
                    source: "System",
                }])
            }
        }
    }, [])

    // Save messages to localStorage whenever they change
    useEffect(() => {
        if (typeof window !== "undefined" && messages.length > 0) {
            localStorage.setItem("ksp_chat_history", JSON.stringify(messages))
        }
    }, [messages])

    const connect = useCallback(() => {
        if (wsRef.current?.readyState === WebSocket.OPEN || wsRef.current?.readyState === WebSocket.CONNECTING) return

        const host = typeof window !== "undefined" ? window.location.hostname : "localhost"
        const ws = new WebSocket(`ws://${host}:8000/ws/chat`)
        wsRef.current = ws

        ws.onopen = () => {
            setConnected(true)
        }

        ws.onclose = () => {
            setConnected(false)
        }

        ws.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data)

                if (data.type === "typing") {
                    setIsTyping(data.status)
                } else if (data.type === "message") {
                    setIsTyping(false)
                    setMessages(prev => [...prev, {
                        id: Date.now().toString(),
                        type: "ai",
                        text: data.text,
                        source: data.source,
                        confidence: data.confidence
                    }])
                } else if (data.type === "error") {
                    setIsTyping(false)
                    setMessages(prev => [...prev, {
                        id: Date.now().toString(),
                        type: "ai",
                        text: "Error: " + data.text,
                        source: "System Error"
                    }])
                }
            } catch (e) {
                console.error("Failed to parse websocket message", e)
            }
        }
    }, [])

    const sendMessage = (input: string, language: "en" | "kn") => {
        if (!input.trim() || !wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) return

        setMessages(prev => [...prev, {
            id: "user-" + Date.now().toString(),
            type: "user",
            text: input
        }])

        setIsTyping(true)

        wsRef.current.send(JSON.stringify({
            message: input,
            language: language
        }))
    }

    const clearHistory = useCallback(() => {
        const initialMessage = [{
            id: "init",
            type: "ai",
            text: "Welcome to KSP CrimeIQ. How can I assist with your investigation today?",
            source: "System",
        }]
        setMessages(initialMessage)
        if (typeof window !== "undefined") {
            localStorage.setItem("ksp_chat_history", JSON.stringify(initialMessage))
        }
    }, [])

    return { messages, setMessages, isTyping, connected, connect, sendMessage, clearHistory }
}
