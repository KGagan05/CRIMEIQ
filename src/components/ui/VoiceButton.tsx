import { useState, useRef, useEffect } from "react"
import { Mic, Volume2, Loader2, X } from "lucide-react"

interface VoiceButtonProps {
  language: string
  onTranscript: (text: string) => void
  onAudioResponse: (audio: string, text: string) => void
}

type VoiceState = "idle" | "recording" | "processing" | "speaking" | "confirm"

const DISTRICTS = ["Bengaluru", "Mysuru", "Hubli", "Mangalore", "Belagavi", "Tumakuru", "Dharwad"]
const CRIMES = ["Theft", "Robbery", "Assault", "Murder", "Cybercrime", "Fraud", "Vehicle Theft", "Chain Snatching"]

// Fix common mishearings
function fixTranscript(text: string): string {
  const t = text.toLowerCase()
  const fixes: [string, string][] = [
    ["my zero", "mysuru"], ["my sorrow", "mysuru"], ["my survey", "mysuru"],
    ["my server", "mysuru"], ["my showroom", "mysuru"], ["my sir ", "mysuru "],
    ["missouri", "mysuru"], ["mysore", "mysuru"], ["my zoo", "mysuru"],
    ["my source", "mysuru"], ["mi suru", "mysuru"], ["my surah", "mysuru"],
    ["my sewn", "mysuru"], ["my sue", "mysuru"], ["mice or", "mysuru"],
    ["bangalore", "bengaluru"], ["bengalore", "bengaluru"],
    ["belgaum", "belagavi"], ["mangaluru", "mangalore"],
    ["tomorrow", "tumakuru"], ["hubley", "hubli"],
  ]
  let result = t
  for (const [wrong, right] of fixes) {
    result = result.replaceAll(wrong, right)
  }
  return result
}

// Detect if district is missing from transcript
function extractDistrict(text: string): string | null {
  const districts = ["mysuru", "bengaluru", "hubli", "mangalore", "belagavi", "tumakuru", "dharwad"]
  for (const d of districts) {
    if (text.toLowerCase().includes(d)) return d
  }
  return null
}

export default function VoiceButton({ language, onTranscript, onAudioResponse }: VoiceButtonProps) {
  const [state, setState] = useState<VoiceState>("idle")
  const [countdown, setCountdown] = useState(0)
  const [error, setError] = useState("")
  const [pendingTranscript, setPendingTranscript] = useState("")
  const [showDistrictPicker, setShowDistrictPicker] = useState(false)
  const mediaRecorderRef = useRef<MediaRecorder | null>(null)
  const chunksRef = useRef<Blob[]>([])
  const timerRef = useRef<NodeJS.Timeout | null>(null)
  const countRef = useRef<NodeJS.Timeout | null>(null)

  const sendToAI = (transcript: string) => {
    console.log("🎤 VoiceButton sendToAI transcript:", transcript)
    onTranscript(transcript)
    setState("idle")
  }

  const startRecording = async () => {
    setError("")
    setShowDistrictPicker(false)
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      
      let mimeType = 'audio/webm'
      if (typeof MediaRecorder !== 'undefined') {
        if (!MediaRecorder.isTypeSupported(mimeType)) {
          if (MediaRecorder.isTypeSupported('audio/mp4')) {
            mimeType = 'audio/mp4'
          } else if (MediaRecorder.isTypeSupported('audio/ogg')) {
            mimeType = 'audio/ogg'
          } else {
            mimeType = '' // let browser select default
          }
        }
      }

      const mr = mimeType ? new MediaRecorder(stream, { mimeType }) : new MediaRecorder(stream)
      chunksRef.current = []
      mr.ondataavailable = (e) => { if (e.data.size > 0) chunksRef.current.push(e.data) }
      mr.onstop = async () => {
        stream.getTracks().forEach(t => t.stop())
        await sendAudio(new Blob(chunksRef.current, { type: mr.mimeType || 'audio/webm' }))
      }
      mr.start()
      mediaRecorderRef.current = mr
      setState("recording")

      let secs = 6
      setCountdown(secs)
      countRef.current = setInterval(() => { secs -= 1; setCountdown(secs) }, 1000)
      timerRef.current = setTimeout(() => {
        if (mr.state === "recording") { mr.stop(); setState("processing") }
        if (countRef.current) clearInterval(countRef.current)
        setCountdown(0)
      }, 6000)
    } catch {
      setError("Mic denied!")
      setTimeout(() => setError(""), 3000)
    }
  }

  const stopNow = () => {
    if (timerRef.current) clearTimeout(timerRef.current)
    if (countRef.current) clearInterval(countRef.current)
    setCountdown(0)
    if (mediaRecorderRef.current?.state === "recording") {
      mediaRecorderRef.current.stop()
      setState("processing")
    }
  }

  const sendAudio = async (blob: Blob) => {
    try {
      const extension = blob.type.split('/')[1]?.split(';')[0] || 'webm'
      const fd = new FormData()
      fd.append("file", blob, `audio.${extension}`)

      const host = typeof window !== "undefined" ? window.location.hostname : "localhost"
      const res = await fetch(`http://${host}:8000/api/voice/transcribe?language=${language}`, {
        method: "POST", body: fd
      })
      const data = await res.json()
      
      if (data.error) {
        console.error("🎤 Transcription failed:", data.error)
        setError(data.error)
        setTimeout(() => setError(""), 3000)
        setState("idle")
        return
      }

      let transcript = fixTranscript(data.transcript || "")
      console.log("🎤 Raw:", data.transcript, "→ Fixed:", transcript)

      if (!transcript.trim()) {
        setError("Didn't catch that. Try again!")
        setTimeout(() => setError(""), 3000)
        setState("idle")
        return
      }

      // Check if district is missing - show picker
      const district = extractDistrict(transcript)
      if (!district && (transcript.includes("case") || transcript.includes("theft") || transcript.includes("crime"))) {
        setPendingTranscript(transcript)
        setShowDistrictPicker(true)
        setState("confirm")
        return
      }

      setState("processing")
      sendToAI(transcript)
    } catch (e) {
      console.error("🎤 Network connection error during transcription:", e)
      setError("Network error")
      setTimeout(() => setError(""), 3000)
      setState("idle")
    }
  }

  const handleClick = () => {
    if (state === "idle") startRecording()
    else if (state === "recording") stopNow()
    else if (state === "speaking") { window.speechSynthesis?.cancel(); setState("idle") }
  }

  const cfg = {
    idle: { bg: "rgba(6,182,212,0.1)", border: "#06B6D4", color: "#06B6D4", pulse: false, label: "VOICE" },
    recording: { bg: "rgba(220,38,38,0.15)", border: "#ef4444", color: "#ef4444", pulse: true, label: countdown > 0 ? `${countdown}s` : "STOP" },
    processing: { bg: "rgba(234,179,8,0.1)", border: "#eab308", color: "#eab308", pulse: false, label: "..." },
    speaking: { bg: "rgba(34,197,94,0.1)", border: "#22c55e", color: "#22c55e", pulse: true, label: "MUTE" },
    confirm: { bg: "rgba(168,85,247,0.1)", border: "#a855f7", color: "#a855f7", pulse: false, label: "?" },
  }
  const c = cfg[state]
  const Icon = state === "processing" ? Loader2 : state === "speaking" ? Volume2 : Mic

  return (
    <div style={{ position: "relative", display: "flex", flexDirection: "column", alignItems: "center", gap: "3px" }}>
      <button onClick={handleClick}
        style={{ width: "42px", height: "42px", borderRadius: "50%", background: c.bg, border: `2px solid ${c.border}`, cursor: state === "processing" ? "default" : "pointer", display: "flex", alignItems: "center", justifyContent: "center", position: "relative", transition: "all 0.2s", boxShadow: state !== "idle" ? `0 0 14px ${c.border}40` : "none" }}>
        {c.pulse && <span style={{ position: "absolute", inset: "-5px", borderRadius: "50%", border: `2px solid ${c.border}`, animation: "vpulse 1s ease-in-out infinite" }} />}
        <Icon size={17} color={c.color} style={state === "processing" ? { animation: "vspin 1s linear infinite" } : {}} />
      </button>
      <span style={{ fontSize: "9px", color: c.color, fontWeight: 700, letterSpacing: "0.06em", minWidth: "36px", textAlign: "center" }}>{c.label}</span>

      {/* District picker when district not detected */}
      {showDistrictPicker && (
        <div style={{ position: "absolute", bottom: "56px", right: "0", background: "rgba(15,23,42,0.98)", border: "1px solid rgba(168,85,247,0.4)", borderRadius: "12px", padding: "12px", width: "220px", zIndex: 999, boxShadow: "0 8px 32px rgba(0,0,0,0.6)" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "8px" }}>
            <span style={{ fontSize: "11px", color: "#a855f7", fontWeight: 700 }}>Which district?</span>
            <button onClick={() => { setShowDistrictPicker(false); setState("idle") }} style={{ background: "none", border: "none", cursor: "pointer", color: "#64748b" }}><X size={12} /></button>
          </div>
          <p style={{ fontSize: "10px", color: "#64748b", marginBottom: "8px" }}>"{pendingTranscript}"</p>
          <div style={{ display: "flex", flexWrap: "wrap", gap: "4px" }}>
            {DISTRICTS.map(d => (
              <button key={d} onClick={() => {
                const full = `${pendingTranscript} in ${d.toLowerCase()}`
                setShowDistrictPicker(false)
                setState("processing")
                sendToAI(full)
              }} style={{ background: "rgba(168,85,247,0.1)", border: "1px solid rgba(168,85,247,0.3)", borderRadius: "6px", padding: "4px 8px", color: "#c4b5fd", fontSize: "11px", cursor: "pointer", fontWeight: 600 }}>
                {d}
              </button>
            ))}
            <button onClick={() => {
              setShowDistrictPicker(false)
              setState("processing")
              sendToAI(pendingTranscript)
            }} style={{ background: "rgba(6,182,212,0.1)", border: "1px solid rgba(6,182,212,0.3)", borderRadius: "6px", padding: "4px 8px", color: "#67e8f9", fontSize: "11px", cursor: "pointer" }}>
              All districts
            </button>
          </div>
        </div>
      )}

      {error && (
        <div style={{ position: "absolute", bottom: "54px", left: "50%", transform: "translateX(-50%)", background: "rgba(15,23,42,0.95)", border: "1px solid #ef4444", color: "#fca5a5", fontSize: "11px", padding: "6px 12px", borderRadius: "8px", whiteSpace: "nowrap", zIndex: 999 }}>
          {error}
        </div>
      )}
      <style>{`
        @keyframes vpulse { 0%,100%{transform:scale(1);opacity:0.7} 50%{transform:scale(1.5);opacity:0} }
        @keyframes vspin  { to{transform:rotate(360deg)} }
      `}</style>
    </div>
  )
}