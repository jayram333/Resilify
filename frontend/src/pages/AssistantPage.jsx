import React, { useState, useRef, useEffect } from 'react';
import {
  Bot,
  Send,
  Sparkles,
  User,
  ShieldCheck,
  HelpCircle,
  Lightbulb,
  HeartHandshake
} from 'lucide-react';
import api from '../services/api';

const PROMPT_SUGGESTIONS = [
  'How do I handle insulting comments without escalating?',
  'What is the 20-20-20 rule for reducing digital eye strain?',
  'How can I break the habit of scrolling late at night?',
  'Tips for staying focused during deep work or study sessions',
  'What are the warning signs of digital burnout?'
];

const AssistantPage = () => {
  const [messages, setMessages] = useState([
    {
      id: 'm0',
      sender: 'assistant',
      text: "Hello! I am your AI Digital Wellness and Social Media Resilience Assistant. I'm here to offer evidence-based guidance on healthy screen habits, responding safely to toxic interactions, setting focus boundaries, and balancing daily life with technology.",
      time: 'Just now'
    }
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSend = async (messageText) => {
    const textToSend = messageText || input;
    if (!textToSend.trim() || loading) return;

    const userMsg = {
      id: Date.now().toString(),
      sender: 'user',
      text: textToSend,
      time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    };

    setMessages((prev) => [...prev, userMsg]);
    setInput('');
    setLoading(true);

    try {
      const res = await api.post('/assistant/chat', { message: textToSend });
      const assistantMsg = {
        id: (Date.now() + 1).toString(),
        sender: 'assistant',
        text: res.data.reply,
        mode: res.data.mode || 'Evidence-Based Wellness Knowledge Base',
        time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      };
      setMessages((prev) => [...prev, assistantMsg]);
    } catch (err) {
      // Local fallback intelligent response
      let reply = "Maintaining digital wellness is essential. Prioritize intentional consumption over passive doomscrolling, take regular offline breaks, and safeguard your emotional equilibrium.";
      const q = textToSend.toLowerCase();

      if (q.includes('insult') || q.includes('harass') || q.includes('toxic') || q.includes('troll')) {
        reply = "When faced with hostile or harassing online remarks:\n1. Pause and breathe: Hostile actors thrive on emotional reactivity.\n2. Disengage: Do not participate in public flame wars.\n3. Document: Take timestamped screenshots if threats or targeted harassment occur.\n4. Enforce Boundaries: Block or mute the individual immediately.\n5. Reach Out: Connect with trusted peers, workplace/campus support, or helpline professionals.";
      } else if (q.includes('20-20-20') || q.includes('eye') || q.includes('strain')) {
        reply = "The 20-20-20 Rule is an optometrist-backed protocol:\nEvery 20 minutes spent looking at a digital display, redirect your gaze to an object at least 20 feet (6 meters) away for a minimum of 20 seconds. This allows ciliary eye muscles to relax and reduces digital eye fatigue.";
      } else if (q.includes('night') || q.includes('sleep') || q.includes('scroll')) {
        reply = "To defeat bedtime doomscrolling:\n1. Implement a 'Digital Curfew' 45–60 minutes before sleep.\n2. Charge your mobile device across the room rather than beside your pillow.\n3. Activate grayscale / black & white display settings in your phone's accessibility options after 9:30 PM — removing color dramatically reduces dopamine-driven reward loops.";
      } else if (q.includes('focus') || q.includes('study') || q.includes('exam')) {
        reply = "For deep concentration during focused work or study sessions:\n1. Use the Pomodoro or 50/10 Focus Sprint method.\n2. Place smartphones in another room in 'Do Not Disturb' mode.\n3. Use website blockers for video feeds and algorithmic timelines during focus time.\n4. Remember: task-switching consumes up to 40% of cognitive energy.";
      }

      const fallbackMsg = {
        id: (Date.now() + 1).toString(),
        sender: 'assistant',
        text: reply,
        mode: 'Resilience Knowledge Engine',
        time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      };
      setMessages((prev) => [...prev, fallbackMsg]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-slate-900 dark:text-white">
          Digital Wellness Interactive Assistant
        </h1>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          Ask questions regarding social media resilience, cyberbullying coping strategies, and academic screen balance.
        </p>
      </div>

      {/* Main Chat Box Container */}
      <div className="glass-card flex flex-col h-[650px] overflow-hidden border border-slate-200 dark:border-slate-800">
        {/* Chat Header */}
        <div className="flex items-center justify-between border-b border-slate-100 bg-white/50 px-6 py-4 dark:border-slate-800 dark:bg-slate-900/50">
          <div className="flex items-center gap-3">
            <div className="h-10 w-10 rounded-2xl bg-gradient-to-tr from-indigo-600 to-purple-600 flex items-center justify-center text-white shadow-md shadow-indigo-500/25">
              <Bot className="h-5 w-5" />
            </div>
            <div>
              <h3 className="font-bold text-sm text-slate-900 dark:text-white">Resilify Assistant</h3>
              <p className="text-[11px] text-emerald-600 dark:text-emerald-400 font-medium">● Educational Wellness Model Active</p>
            </div>
          </div>
          <span className="text-[11px] px-2.5 py-1 rounded-full bg-slate-100 dark:bg-slate-800 text-slate-500 font-medium">
            Confidential Session
          </span>
        </div>

        {/* Message Stream */}
        <div className="flex-1 overflow-y-auto p-6 space-y-4">
          {messages.map((msg) => (
            <div
              key={msg.id}
              className={`flex items-start gap-3 ${
                msg.sender === 'user' ? 'flex-row-reverse' : 'flex-row'
              }`}
            >
              <div
                className={`h-8 w-8 rounded-full flex items-center justify-center shrink-0 text-xs font-bold ${
                  msg.sender === 'user'
                    ? 'bg-indigo-600 text-white'
                    : 'bg-purple-100 dark:bg-purple-950 text-purple-600 dark:text-purple-300'
                }`}
              >
                {msg.sender === 'user' ? <User className="h-4 w-4" /> : <Bot className="h-4 w-4" />}
              </div>

              <div
                className={`max-w-xl rounded-2xl p-4 text-xs sm:text-sm leading-relaxed shadow-sm ${
                  msg.sender === 'user'
                    ? 'bg-indigo-600 text-white rounded-tr-none'
                    : 'bg-slate-100 text-slate-800 dark:bg-slate-800 dark:text-slate-100 rounded-tl-none border border-slate-200/60 dark:border-slate-750'
                }`}
              >
                <div className="whitespace-pre-line">{msg.text}</div>
                <div
                  className={`mt-2 flex items-center justify-between text-[10px] ${
                    msg.sender === 'user' ? 'text-indigo-200' : 'text-slate-400'
                  }`}
                >
                  <span>{msg.mode || ''}</span>
                  <span>{msg.time}</span>
                </div>
              </div>
            </div>
          ))}

          {loading && (
            <div className="flex items-center gap-3">
              <div className="h-8 w-8 rounded-full bg-purple-100 dark:bg-purple-950 text-purple-600 flex items-center justify-center">
                <Bot className="h-4 w-4 animate-spin" />
              </div>
              <div className="bg-slate-100 dark:bg-slate-800 rounded-2xl rounded-tl-none p-3.5 text-xs text-slate-500 flex items-center gap-1.5">
                <span className="h-2 w-2 rounded-full bg-indigo-500 animate-pulse"></span>
                <span className="h-2 w-2 rounded-full bg-indigo-500 animate-pulse delay-100"></span>
                <span className="h-2 w-2 rounded-full bg-indigo-500 animate-pulse delay-200"></span>
                Synthesizing resilience advice...
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* Suggested Prompts Pills */}
        <div className="px-6 py-2 bg-slate-50/80 dark:bg-slate-900/60 border-t border-slate-100 dark:border-slate-800 flex gap-2 overflow-x-auto text-[11px]">
          {PROMPT_SUGGESTIONS.map((s, idx) => (
            <button
              key={idx}
              onClick={() => handleSend(s)}
              className="px-3 py-1 rounded-full whitespace-nowrap bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300 hover:border-indigo-500 transition"
            >
              {s}
            </button>
          ))}
        </div>

        {/* Input Bar */}
        <div className="p-4 bg-white dark:bg-slate-900 border-t border-slate-100 dark:border-slate-800">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleSend();
            }}
            className="flex items-center gap-2"
          >
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask a question about digital balance, cyber safety, or focus habits..."
              className="flex-1 rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs sm:text-sm text-slate-900 focus:border-indigo-500 focus:bg-white focus:outline-none dark:border-slate-800 dark:bg-slate-950 dark:text-white"
            />
            <button
              type="submit"
              disabled={loading || !input.trim()}
              className="rounded-xl bg-indigo-600 p-3 text-white shadow-md shadow-indigo-500/25 hover:bg-indigo-500 disabled:opacity-50 transition"
            >
              <Send className="h-4 w-4" />
            </button>
          </form>
        </div>
      </div>
    </div>
  );
};

export default AssistantPage;
