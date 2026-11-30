"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { listWorkshopCapabilities, resolveWorkshopIntent } from "@/lib/assistant/command-router.mjs";
import { useWorkspaceMode } from "./workshop-context";

type Message = { id: number; role: "ustaad" | "you"; text: string };
type SpeechResult = { transcript: string };
type SpeechResultList = ArrayLike<SpeechResult> & { isFinal?: boolean };
type SpeechEvent = { results: ArrayLike<SpeechResultList> };
type SpeechRecognitionLike = {
  lang: string;
  interimResults: boolean;
  continuous: boolean;
  onstart: (() => void) | null;
  onresult: ((event: SpeechEvent) => void) | null;
  onend: (() => void) | null;
  onerror: ((event: { error?: string }) => void) | null;
  start: () => void;
  stop: () => void;
};
type SpeechWindow = Window & {
  SpeechRecognition?: new () => SpeechRecognitionLike;
  webkitSpeechRecognition?: new () => SpeechRecognitionLike;
};

type ConsoleStatus = "ready" | "listening" | "processing" | "speaking";

export function WorkshopConsole() {
  const router = useRouter();
  const pathname = usePathname();
  const { setMode: setWorkspaceMode } = useWorkspaceMode();
  const [open, setOpen] = useState(false);
  const [input, setInput] = useState("");
  const [language, setLanguage] = useState<"hi-IN" | "en-IN">("hi-IN");
  const [voiceReplies, setVoiceReplies] = useState(true);
  const [status, setStatus] = useState<ConsoleStatus>("ready");
  const [interim, setInterim] = useState("");
  const [messages, setMessages] = useState<Message[]>([]);
  const [welcomeMode, setWelcomeMode] = useState<"choose" | "speak" | "write">("choose");
  const recognition = useRef<SpeechRecognitionLike | null>(null);
  const messageId = useRef(1);
  const messageEnd = useRef<HTMLDivElement>(null);

  useEffect(() => {
    messageEnd.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages, interim, open]);

  useEffect(() => {
    if (!open) return;
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        recognition.current?.stop();
        window.speechSynthesis?.cancel();
        setStatus("ready");
        setOpen(false);
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [open]);

  useEffect(() => () => {
    recognition.current?.stop();
    if (typeof window !== "undefined") window.speechSynthesis?.cancel();
  }, []);

  const say = useCallback((text: string) => {
    if (!voiceReplies || typeof window === "undefined" || !("speechSynthesis" in window)) {
      setStatus("ready");
      return;
    }
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = language;
    const voices = window.speechSynthesis.getVoices();
    const locale = language.toLowerCase();
    const matchingVoice = voices.find((voice) => voice.lang.toLowerCase() === locale)
      ?? voices.find((voice) => voice.lang.toLowerCase().startsWith(locale.split("-")[0]));
    if (matchingVoice) utterance.voice = matchingVoice;
    utterance.rate = 0.96;
    utterance.pitch = 0.94;
    utterance.onstart = () => setStatus("speaking");
    utterance.onend = () => setStatus("ready");
    utterance.onerror = () => setStatus("ready");
    window.speechSynthesis.speak(utterance);
  }, [language, voiceReplies]);

  const reply = useCallback((text: string) => {
    setMessages((current) => [...current, { id: ++messageId.current, role: "ustaad" as const, text }].slice(-40));
    say(text);
  }, [say]);

  const navigateMode = useCallback((mode: "diagnose" | "billing") => {
    setWorkspaceMode(mode);
    if (pathname !== "/workspace") router.push("/workspace");
  }, [pathname, router, setWorkspaceMode]);

  const visibleContext = useCallback(() => {
    if (pathname !== "/workspace") return "You're on the Ustaad landing page. The workspace is where diagnosis and billing happen.";
    const selectedTab = document.querySelector<HTMLElement>('[role="tab"][aria-selected="true"]')?.innerText.toLowerCase() ?? "diagnose";
    const panel = document.querySelector<HTMLElement>('[role="tabpanel"]:not([hidden])');
    const resultPanel = panel?.querySelector<HTMLElement>(".result-panel");
    const resultText = resultPanel?.innerText.replace(/\s+/g, " ").trim() ?? "";
    if (selectedTab.includes("bill")) {
      return "You're in billing. Check customer details, every line item, quantities, rates and the calculated total. Edit anything that's wrong, then generate the customer PDF only after reviewing it. I won't submit or share it for you.";
    }
    if (/We couldn't complete the diagnosis/i.test(resultText)) {
      return `The diagnosis request did not complete. The workspace shows: ${resultText.slice(0, 360)}. Check the connection and retry with the same recording if it is still available.`;
    }
    if (/Ustaad is examining the symptoms/i.test(resultText)) {
      return "The diagnosis is still processing. Wait for the result, then review its verification status, evidence and safety guidance before acting.";
    }
    if (resultText && !/Ready when you are|Your findings are being prepared/i.test(resultText) && /Customer-ready explanation|What Ustaad heard|Extracted equipment code|REFERENCE-BASED|NOT VERIFIED/i.test(resultText)) {
      const excerpt = resultText.slice(0, 520);
      return `A diagnosis result is visible. Review its verification status, evidence, source and safety guidance before acting. Here's what the workspace currently shows: ${excerpt}`;
    }
    return "You're in fault diagnosis. No completed result is visible yet. Record or upload the customer's complaint, optionally add a photo, then analyse it. Review the result, its evidence and uncertainty before moving to billing.";
  }, [pathname]);

  const runCommand = useCallback((raw: string) => {
    const value = raw.trim();
    if (!value) return;
    setMessages((current) => [...current, { id: ++messageId.current, role: "you" as const, text: value }].slice(-40));
    setInput("");
    setInterim("");
    setStatus("processing");
    const intent = resolveWorkshopIntent(value);

    if (intent === "help") {
      reply(`I can ${listWorkshopCapabilities().join(", ").toLowerCase()}. I can read the result on screen, but I won't invent a diagnosis or make a change without your review.`);
      return;
    }
    if (intent === "back") {
      router.back();
      reply("Going back one page.");
      return;
    }
    if (intent === "signup") {
      reply("I'll open the sign-up page.");
      router.push("/signup");
      return;
    }
    if (intent === "billing") {
      reply("Opening billing. Check every item and the total before generating the PDF.");
      navigateMode("billing");
      return;
    }
    if (intent === "diagnose") {
      reply("Opening diagnosis. Start with the customer's complaint; we'll review the evidence before deciding what it means.");
      navigateMode("diagnose");
      return;
    }
    if (intent === "context") {
      const asksForDiagnosis = /(previous result|show.*result|diagnos|fault)/i.test(value);
      const activeTab = document.querySelector<HTMLElement>('[role="tab"][aria-selected="true"]')?.innerText.toLowerCase() ?? "";
      if (asksForDiagnosis && (pathname !== "/workspace" || activeTab.includes("bill"))) {
        setWorkspaceMode("diagnose");
        if (pathname !== "/workspace") router.push("/workspace");
        reply("Opening the diagnosis view. If a result has already been completed in this session, it will be there for you to review.");
        return;
      }
      reply(visibleContext());
      return;
    }
    if (intent === "workflow") {
      reply("Ustaad follows a simple flow: capture the complaint, add a photo if useful, review grounded diagnosis and safety guidance, then prepare and verify the bill. You can open either workspace from here.");
      router.push("/#how-it-works");
      return;
    }
    reply("I didn't quite get that. Try: open diagnosis, take me to billing, what's next, explain this result, or what can you do?");
  }, [navigateMode, pathname, reply, router, setWorkspaceMode, visibleContext]);

  const startListening = () => {
    if (status === "listening") {
      recognition.current?.stop();
      return;
    }
    const speechWindow = window as SpeechWindow;
    const Engine = speechWindow.SpeechRecognition || speechWindow.webkitSpeechRecognition;
    if (!Engine) {
      reply("Voice input isn't supported in this browser. You can still type to me here.");
      return;
    }
    window.speechSynthesis?.cancel();
    const instance = new Engine();
    recognition.current = instance;
    instance.lang = language;
    instance.interimResults = true;
    instance.continuous = false;
    instance.onstart = () => setStatus("listening");
    instance.onresult = (event) => {
      const result = event.results[event.results.length - 1];
      const transcript = result?.[0]?.transcript ?? "";
      if (result?.isFinal) runCommand(transcript);
      else setInterim(transcript);
    };
    instance.onerror = (event) => {
      setStatus("ready");
      setInterim("");
      if (event.error && event.error !== "no-speech" && event.error !== "aborted") reply("I couldn't hear that clearly. Try again or type your instruction.");
    };
    instance.onend = () => {
      setStatus((current) => current === "listening" ? "ready" : current);
      setInterim("");
    };
    try { instance.start(); } catch { setStatus("ready"); }
  };

  const statusLabel: Record<ConsoleStatus, string> = {
    ready: "READY",
    listening: "LISTENING",
    processing: "THINKING",
    speaking: "SPEAKING",
  };

  return (
    <>
      <button className={`voice-launcher ${open ? "is-open" : ""}`} onClick={() => setOpen((value) => !value)} aria-expanded={open} aria-controls="ustaad-workshop-console" aria-label={open ? "Close Workshop Console" : "Open Workshop Console"}>
        <span className={`launcher-wave ${status === "listening" ? "is-listening" : ""}`}><i/><i/><i/><i/></span>
        <span>{open ? "Close console" : "Talk to Ustaad"}</span><b>{open ? "×" : "↗"}</b>
      </button>
      {open && <aside className="voice-terminal workshop-console" id="ustaad-workshop-console" aria-label="Ustaad Workshop Console">
        <div className="terminal-head">
          <div><span className={`terminal-live terminal-state-${status}`}><i/> {statusLabel[status]}</span><h3>Workshop Console</h3></div>
          <button onClick={() => { recognition.current?.stop(); window.speechSynthesis?.cancel(); setStatus("ready"); setOpen(false); }} aria-label="Close console">×</button>
        </div>
        {messages.length === 0 && <div className="console-welcome"><span className="console-welcome-kicker">YOUR WORKSHOP ASSISTANT</span><h4>How would you like to start?</h4><p>Ask anything, or tell me what is happening.</p><div className="console-start-actions"><button type="button" className={welcomeMode === "speak" ? "selected" : ""} onClick={() => { setWelcomeMode("speak"); startListening(); }}><span>&#9684;))</span><b>Speak</b><small>Hindi &middot; Hinglish &middot; English</small></button><button type="button" className={welcomeMode === "write" ? "selected" : ""} onClick={() => { setWelcomeMode("write"); document.getElementById("ustaad-console-input")?.focus(); }}><span>&#9998;</span><b>Write</b><small>Type your question</small></button></div><button type="button" className="console-suggestion" onClick={() => runCommand("What can you do?")}>Try asking: <strong>&ldquo;What can you do?&rdquo;</strong> <span>&rarr;</span></button></div>}
        <div className="terminal-messages" aria-live="polite" aria-relevant="additions text">
          {messages.map((message) => <div className={`terminal-message ${message.role === "you" ? "you" : "ustaad"}`} key={message.id}><span>{message.role === "you" ? "YOU" : "USTAAD"}</span><p>{message.text}</p></div>)}
          {interim && <div className="terminal-message you is-interim"><span>HEARING</span><p>{interim}</p></div>}
          <div ref={messageEnd} />
        </div>
        <div className="console-actions">
          <span>QUICK ACTIONS</span>
          <div><button onClick={() => runCommand("Open diagnosis")}>Diagnose</button><button onClick={() => runCommand("Take me to billing")}>Billing</button></div>
        </div>
        <form className="terminal-input" onSubmit={(event) => { event.preventDefault(); runCommand(input); }}>
          <input id="ustaad-console-input" value={input} onChange={(event) => { setInput(event.target.value); if (event.target.value) setWelcomeMode("write"); }} placeholder="Ask Ustaad anything..." aria-label="Type a command for Ustaad" />
          <button type="button" className={status === "listening" ? "listening" : ""} onClick={startListening} aria-label={status === "listening" ? "Stop listening" : "Speak to Ustaad"}>{status === "listening" ? "■" : "🎙"}</button>
          <button type="submit" aria-label="Send message" disabled={!input.trim()}>↗</button>
        </form>
        <div className="console-preferences"><label>Voice input language <select value={language} onChange={(event) => setLanguage(event.target.value as "hi-IN" | "en-IN")}><option value="hi-IN">Hindi / Hinglish</option><option value="en-IN">English</option></select></label><label className="console-voice-toggle"><input type="checkbox" checked={voiceReplies} onChange={(event) => { setVoiceReplies(event.target.checked); if (!event.target.checked) { window.speechSynthesis?.cancel(); setStatus("ready"); } }} /> Speak replies</label></div>
      </aside>}
    </>
  );
}

