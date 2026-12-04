"use client";

import { useState, useRef } from "react";
import { Mic, MicOff } from "lucide-react";

interface Props {
  onTranscript: (text: string) => void;
}

export function VoiceInputButton({ onTranscript }: Props) {
  const [listening, setListening] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const recognitionRef = useRef<any>(null);

  const toggleVoice = () => {
    setNotice(null);
    if (listening && recognitionRef.current) {
      recognitionRef.current.stop();
      setListening(false);
      return;
    }

    const SpeechRecognition =
      (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;

    if (!SpeechRecognition) {
      setNotice(
        "Voice dictation is not supported in this browser (works in Chrome / Edge). Please type your concern below."
      );
      return;
    }

    const recognition = new SpeechRecognition();
    recognition.lang = "en-PK";
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;

    recognition.onresult = (event: any) => {
      const spoken = event?.results?.[0]?.[0]?.transcript || "";
      if (spoken) {
        onTranscript(spoken);
      }
      setListening(false);
    };

    recognition.onerror = (event: any) => {
      setNotice(`Voice input stopped (${event.error || "unavailable"}). You can type your complaint instead.`);
      setListening(false);
    };

    recognition.onend = () => setListening(false);

    recognitionRef.current = recognition;
    setListening(true);
    recognition.start();
  };

  return (
    <div className="flex flex-col items-end gap-1">
      <button
        type="button"
        onClick={toggleVoice}
        className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-medium transition ${
          listening
            ? "border-red-300 bg-red-50 text-red-700 animate-pulse"
            : "border-slate-300 bg-white text-slate-700 hover:bg-slate-50"
        }`}
      >
        {listening ? <MicOff className="h-3.5 w-3.5" /> : <Mic className="h-3.5 w-3.5" />}
        {listening ? "Stop Listening" : "Speak Complaint"}
      </button>
      {notice && <p className="text-[11px] text-amber-700 text-right max-w-xs">{notice}</p>}
    </div>
  );
}
