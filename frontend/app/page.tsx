"use client";
import { useState, useRef, useEffect, useCallback } from "react";
import { ThemeProvider, useTheme } from "@/lib/theme";
import {
  Home,
  MessageCircle,
  Mic,
  Send,
  Image,
  Sun,
  Moon,
  Bot,
  BookOpen,
  Headphones,
  ChevronRight,
  Loader2,
  User,
  X,
  AlertCircle,
  StopCircle,
  ClipboardCheck,
  Upload,
  FileText,
  ChevronLeft,
  CheckCircle2,
  Award,
  LogIn,
} from "lucide-react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { AuthProvider, useAuth } from "@/lib/auth-context";

type Tab = "home" | "chat" | "quiz";

interface ChatMsg {
  role: "user" | "assistant";
  content: string;
  structured?: any;
  timestamp: Date;
  image?: string;
}

interface ChatSession {
  id: string;
  title: string;
  messages: ChatMsg[];
  createdAt: Date;
}

function generateId(): string {
  return Date.now().toString(36) + Math.random().toString(36).slice(2, 9);
}

function createWelcomeMsg(): ChatMsg {
  return {
    role: "assistant",
    content:
      "Chào bạn! Tôi là gia sư TOEIC AI. Bạn có thể gửi ảnh đề bài hoặc đặt câu hỏi về ngữ pháp, từ vựng nhé!",
    timestamp: new Date(),
  };
}

function getSessionTitle(messages: ChatMsg[]): string {
  const firstUser = messages.find((m) => m.role === "user");
  return firstUser
    ? firstUser.content.slice(0, 50) +
        (firstUser.content.length > 50 ? "..." : "")
    : "Trò chuyện mới";
}

function sanitizeLatex(text: string): string {
  return text
    .replace(/\$\\rightarrow\$|\$\\to\$/g, "→")
    .replace(/\$\\Rightarrow\$|\$\\implies\$/g, "⇒")
    .replace(/\$\\leftarrow\$|\$\\gets\$/g, "←")
    .replace(/\$\\leftrightarrow\$|\$\\iff\$/g, "↔")
    .replace(/\$\\cdot\$/g, "·")
    .replace(/\$\{([^}]+)\}\$/g, "$1")
    .replace(/\$(.+?)\$/g, (_, m) => m.trim());
}

const API_BASE = "";

function HomeTab({ onStartChat }: { onStartChat: () => void }) {
  const { theme, toggle } = useTheme();

  const features = [
    {
      icon: <BookOpen size={22} />,
      title: "Giải đề TOEIC",
      desc: "Chụp ảnh đề bài, AI nhận diện OCR và giải chi tiết từng câu.",
    },
    {
      icon: <MessageCircle size={22} />,
      title: "Hỏi đáp ngữ pháp",
      desc: "Hỏi bất kỳ cấu trúc ngữ pháp nào, nhận giải thích bằng tiếng Việt.",
    },
    {
      icon: <Headphones size={22} />,
      title: "Luyện nghe & Nói",
      desc: "Luyện phát âm và nghe với giọng đọc chuẩn (sắp ra mắt).",
    },
    {
      icon: <Bot size={22} />,
      title: "Cá nhân hóa",
      desc: "AI ghi nhớ lỗi sai và gợi ý bài tập phù hợp với trình độ của bạn.",
    },
  ];

  return (
    <div className="flex-1 overflow-y-auto px-4 pt-6 pb-4 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-surface-dark dark:text-white">
            Toeic Bird
          </h1>
          <p className="text-sm text-slate-500 dark:text-neutral-400 mt-1">
            Gia sư TOEIC cá nhân của bạn
          </p>
        </div>
        <button
          onClick={toggle}
          className="w-10 h-10 rounded-full bg-surface-card dark:bg-surface-card-dark flex items-center justify-center text-slate-600 dark:text-neutral-300 hover:bg-slate-200 dark:hover:bg-neutral-700 transition"
        >
          {theme === "light" ? <Moon size={18} /> : <Sun size={18} />}
        </button>
      </div>

      <div className="rounded-3xl p-5 text-white space-y-2 bg-gradient-to-br from-accent via-accent-600 to-accent-700 shadow-lg shadow-accent/25 animate-gradient">
        <h2 className="text-lg font-bold">Chào bạn! 👋</h2>
        <p className="text-sm text-white/80 leading-relaxed">
          Tôi có thể giúp bạn giải bài tập TOEIC Part 5, 6, 7, giải thích ngữ
          pháp và từ vựng một cách dễ hiểu.
        </p>
        <button
          onClick={onStartChat}
          className="mt-2 inline-flex items-center gap-1.5 bg-white/20 hover:bg-white/30 transition rounded-full px-4 py-2 text-sm font-medium backdrop-blur-sm"
        >
          Bắt đầu ngay <ChevronRight size={16} />
        </button>
      </div>

      <div className="space-y-3">
        <h3 className="text-sm font-semibold text-slate-500 dark:text-neutral-400 uppercase tracking-wider">
          Tính năng
        </h3>
        <div className="grid grid-cols-1 gap-3">
          {features.map((f, i) => (
            <div
              key={i}
              className="flex items-start gap-3 p-4 rounded-2xl bg-surface-card dark:bg-surface-card-dark border border-slate-200 dark:border-neutral-800 hover:shadow-md hover:shadow-accent/5 hover:border-accent/20 transition-all duration-300 hover:-translate-y-0.5"
            >
              <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-accent to-accent-600 text-white flex items-center justify-center shrink-0 shadow-sm">
                {f.icon}
              </div>
              <div>
                <h4 className="font-semibold text-sm text-surface-dark dark:text-white">
                  {f.title}
                </h4>
                <p className="text-xs text-slate-500 dark:text-neutral-400 mt-0.5 leading-relaxed">
                  {f.desc}
                </p>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

function ChatTab({
  messages,
  setMessages,
  onNewChat,
  onToggleSessions,
  sessionId,
  onTitleChange,
}: {
  messages: ChatMsg[];
  setMessages: React.Dispatch<React.SetStateAction<ChatMsg[]>>;
  onNewChat: () => void;
  onToggleSessions: () => void;
  sessionId?: string;
  onTitleChange?: (title: string) => void;
}) {
  const { getCurrentToken } = useAuth();
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const endRef = useRef<HTMLDivElement>(null);
  const fileRef = useRef<HTMLInputElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const fetchedRef = useRef(false);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);
  const titleSentRef = useRef(false);

  const handleSend = async () => {
    if (!input.trim() && !selectedFile) return;

    const userMsg: ChatMsg = {
      role: "user",
      content: input || (selectedFile ? "Giải bài tập trong ảnh này." : ""),
      timestamp: new Date(),
      image: selectedFile
        ? URL.createObjectURL(selectedFile)
        : undefined,
    };
    setMessages((prev) => [...prev, userMsg]);
    if (!titleSentRef.current && onTitleChange) {
      onTitleChange(getSessionTitle(messages.concat(userMsg)));
      titleSentRef.current = true;
    }
    setInput("");
    setIsLoading(true);
    setError(null);

    try {
      if (selectedFile) {
        const fd = new FormData();
        fd.append("image_file", selectedFile);
        fd.append("message", input);
        fd.append("mode", "auto");
        if (sessionId) fd.append("session_id", sessionId);

        const token = await getCurrentToken();
        const headers: Record<string, string> = {};
        if (token) headers["Authorization"] = `Bearer ${token}`;
        const res = await fetch(`${API_BASE}/api/image/`, {
          method: "POST",
          headers,
          body: fd,
        });
        if (!res.ok) throw new Error("Xử lý ảnh thất bại");
        const data = await res.json();
        setMessages((prev) => [
          ...prev,
          {
            role: "assistant",
            content: data.answer || "Không có phản hồi.",
            structured: data.structured,
            timestamp: new Date(),
          },
        ]);
      } else {
        const token = await getCurrentToken();
        const headers: Record<string, string> = { "Content-Type": "application/json" };
        if (token) headers["Authorization"] = `Bearer ${token}`;
        const res = await fetch(`${API_BASE}/api/chat/`, {
          method: "POST",
headers,
        body: JSON.stringify({ message: input, mode: "auto", session_id: sessionId }),
        });
        if (!res.ok) throw new Error("Gửi tin nhắn thất bại");
        const data = await res.json();
        setMessages((prev) => [
          ...prev,
          {
            role: "assistant",
            content: data.answer || "Không có phản hồi.",
            structured: data.structured,
            timestamp: new Date(),
          },
        ]);
      }
    } catch (err: any) {
      setError(err.message || "Lỗi kết nối");
    } finally {
      setIsLoading(false);
      setSelectedFile(null);
    }
  };

  return (
    <div className="flex-1 flex flex-col h-full">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-slate-200 dark:border-neutral-800 bg-ocean-light/50 dark:bg-accent-900/20">
        <button
          onClick={onToggleSessions}
          className="p-2 text-slate-500 dark:text-neutral-400 hover:text-accent hover:bg-accent/10 rounded-xl transition-all duration-200"
          title="Lịch sử trò chuyện"
        >
          <ChevronRight size={18} className="rotate-180" />
        </button>
        <span className="font-semibold text-sm text-surface-dark dark:text-white flex items-center gap-1.5">
          <img src="/icons/toucan.png" alt="" className="w-5 h-5 rounded-full object-cover" />
          Trò chuyện
        </span>
        <button
          onClick={onNewChat}
          className="p-2 text-slate-500 dark:text-neutral-400 hover:text-accent hover:bg-accent/10 rounded-xl transition-all duration-200"
          title="Trò chuyện mới"
        >
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
            <line x1="12" y1="5" x2="12" y2="19" />
            <line x1="5" y1="12" x2="19" y2="12" />
          </svg>
        </button>
      </div>
      <div className="flex-1 overflow-y-auto px-4 pt-4 pb-2 space-y-4">
        {messages.map((msg, i) => (
          <div
            key={i}
              className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"} animate-fade-in`}
          >
            <div
              className={`max-w-[85%] flex gap-2 ${msg.role === "user" ? "flex-row-reverse" : ""}`}
            >
              <div
                className={`w-7 h-7 rounded-full flex items-center justify-center shrink-0 mt-1 ${
                  msg.role === "user"
                    ? "bg-accent text-white"
                    : "bg-surface-card dark:bg-surface-card-dark text-accent border border-slate-200 dark:border-neutral-800"
                }`}
              >
                {msg.role === "user" ? (
                  <User size={14} />
                ) : (
                  <Bot size={14} />
                )}
              </div>
              <div className="space-y-1.5">
                {msg.image && (
                  <img
                    src={msg.image}
                    alt="upload"
                    className="max-w-48 rounded-xl"
                  />
                )}
                <div
                  className={`message-bubble ${
                    msg.role === "user" ? "user" : "ai"
                  }`}
                >
                  {msg.role === "assistant" ? (
                    <div className="markdown-container">
                      <ReactMarkdown remarkPlugins={[remarkGfm]}>
                        {sanitizeLatex(msg.content)}
                      </ReactMarkdown>
                    </div>
                  ) : (
                    <p className="whitespace-pre-wrap">{msg.content}</p>
                  )}
                </div>
                {msg.structured?.vocabulary &&
                  msg.structured.vocabulary.length > 0 && (
                    <div className="bg-surface-card dark:bg-surface-card-dark rounded-xl border border-slate-200 dark:border-neutral-800 p-3 space-y-1.5">
                      <p className="text-xs font-bold text-slate-500 dark:text-neutral-400 uppercase">
                        Từ vựng
                      </p>
                      {msg.structured.vocabulary.map(
                        (v: any, j: number) => (
                          <div
                            key={j}
                            className="flex justify-between text-xs"
                          >
                            <span className="font-semibold text-accent">
                              {v.word}
                            </span>
                            <span className="text-slate-500 dark:text-neutral-400">
                              {v.meaning_vi}
                            </span>
                          </div>
                        )
                      )}
                    </div>
                  )}
                {msg.structured?.practice_question && (
                  <div className="bg-orange-50 dark:bg-orange-950/30 rounded-xl border border-orange-200 dark:border-orange-800 p-3">
                    <p className="text-xs font-bold text-orange-600 dark:text-orange-400 uppercase mb-1">
                      Luyện tập
                    </p>
                    <p className="text-sm italic text-slate-700 dark:text-neutral-300">
                      {msg.structured.practice_question}
                    </p>
                  </div>
                )}
              </div>
            </div>
          </div>
        ))}
        {isLoading && (
          <div className="flex justify-start">
            <div className="flex gap-2 items-center message-bubble ai">
              <Loader2 size={16} className="animate-spin text-accent" />
              <span className="text-sm text-slate-500">Đang suy nghĩ...</span>
            </div>
          </div>
        )}
        <div ref={endRef} />
      </div>

      {error && (
        <div className="mx-4 mb-2 flex items-center gap-2 bg-red-50 dark:bg-red-950 text-red-600 dark:text-red-400 px-4 py-2 rounded-xl text-xs border border-red-100 dark:border-red-900">
          <AlertCircle size={14} />
          {error}
        </div>
      )}

      <div className="input-area px-4 pb-3 pt-2 border-t border-slate-200 dark:border-neutral-800">
        {selectedFile && (
          <div className="flex items-center gap-2 mb-2 px-3 py-2 bg-surface-card dark:bg-surface-card-dark rounded-xl border border-slate-200 dark:border-neutral-800">
            <Image size={16} className="text-accent" />
            <span className="text-xs text-slate-600 dark:text-neutral-300 truncate flex-1">
              {selectedFile.name}
            </span>
            <button
              onClick={() => setSelectedFile(null)}
              className="text-slate-400 hover:text-red-500"
            >
              <X size={14} />
            </button>
          </div>
        )}
        <div className="flex items-center gap-2 bg-surface-card dark:bg-surface-card-dark rounded-2xl border border-slate-200 dark:border-neutral-800 px-3 py-1.5 focus-within:border-accent/50 focus-within:shadow-sm focus-within:shadow-accent/5 transition-all duration-200">
          <button
            onClick={() => fileRef.current?.click()}
            className="p-1.5 text-slate-400 hover:text-accent transition rounded-lg hover:bg-accent/10"
          >
            <Image size={20} />
          </button>
          <button className="p-1.5 text-slate-400 hover:text-accent transition rounded-lg hover:bg-accent/10">
            <Mic size={20} />
          </button>
          <input
            ref={fileRef}
            type="file"
            accept="image/*,application/pdf"
            className="hidden"
            onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
          />
          <input
            ref={inputRef}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && !isLoading && handleSend()}
            placeholder="Nhập câu hỏi..."
            className="flex-1 py-2 px-1 bg-transparent outline-none text-sm text-surface-dark dark:text-white placeholder:text-slate-400"
          />
          <button
            onClick={handleSend}
            disabled={isLoading || (!input.trim() && !selectedFile)}
            className="p-2 bg-accent text-white rounded-xl hover:bg-accent-600 transition disabled:opacity-40 disabled:cursor-not-allowed"
          >
            {isLoading ? (
              <StopCircle size={18} />
            ) : (
              <Send size={18} />
            )}
          </button>
        </div>
      </div>
    </div>
  );
}

interface QuizQuestion {
  id: number;
  question: string;
  options: { label: string; text: string }[];
  correct: string;
}

interface SavedQuiz {
  id: string;
  title: string;
  date: string;
  total: number;
  part_type: string;
}

function QuizTab() {
  const { getCurrentToken } = useAuth();
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [phase, setPhase] = useState<"upload" | "doing" | "result">("upload");
  const [questions, setQuestions] = useState<QuizQuestion[]>([]);
  const [current, setCurrent] = useState(0);
  const [answers, setAnswers] = useState<Record<number, string>>({});
  const [loading, setLoading] = useState(false);
  const [reviewQuiz, setReviewQuiz] = useState<SavedQuiz | null>(null);
  const [savedQuizzes, setSavedQuizzes] = useState<SavedQuiz[]>([]);
  const [quizId, setQuizId] = useState<string | null>(null);
  const [partType, setPartType] = useState("both");
  const [numInput, setNumInput] = useState("10");
  const numQuestions = Math.min(30, Math.max(1, parseInt(numInput, 10) || 1));
  const fileRef = useRef<HTMLInputElement>(null);

  const fetchQuizzes = async () => {
    try {
      const token = await getCurrentToken();
      const headers: Record<string, string> = {};
      if (token) headers["Authorization"] = `Bearer ${token}`;
      const res = await fetch(`${API_BASE}/api/quiz/`, {
        headers,
      });
      if (res.ok) {
        const data = await res.json();
        setSavedQuizzes((data.quizzes || []).map((q: any) => ({
          id: q.id,
          title: q.title,
          date: new Date(q.created_at).toLocaleDateString("vi-VN"),
          total: q.num_questions,
          part_type: q.part_type,
        })));
      }
    } catch {}
  };

  useEffect(() => { fetchQuizzes(); }, []);

  const handleFile = (f: File) => {
    setFile(f);
    if (f.type.startsWith("image/")) {
      setPreview(URL.createObjectURL(f));
    } else {
      setPreview(null);
    }
  };

  const handleGenerate = async () => {
    if (!file) return;
    setLoading(true);
    try {
      const fd = new FormData();
      fd.append("image_file", file);
      fd.append("part_type", partType);
      fd.append("num_questions", String(numQuestions));

      const token = await getCurrentToken();
      const headers: Record<string, string> = {};
      if (token) headers["Authorization"] = `Bearer ${token}`;
      const res = await fetch(`${API_BASE}/api/quiz/generate`, {
        method: "POST",
        headers,
        body: fd,
      });
      if (!res.ok) throw new Error("Tạo quiz thất bại");
      const data = await res.json();

      const mapped: QuizQuestion[] = (data.questions || []).map((q: any) => ({
        id: q.question_number,
        question: q.question_text,
        options: Object.entries(q.options || {}).map(([label, text]) => ({ label, text: String(text) })),
        correct: q.correct_answer,
      }));

      setQuizId(data.quiz_id);
      setQuestions(mapped);
      setAnswers({});
      setCurrent(0);
      setPhase("doing");
      fetchQuizzes();
    } catch (err: any) {
      alert(err.message || "Lỗi kết nối");
    } finally {
      setLoading(false);
    }
  };

  const startQuiz = async (id: string) => {
    setLoading(true);
    try {
      const token = await getCurrentToken();
      const headers: Record<string, string> = {};
      if (token) headers["Authorization"] = `Bearer ${token}`;
      const res = await fetch(`${API_BASE}/api/quiz/${id}`, {
        headers,
      });
      if (!res.ok) throw new Error("Không thể tải quiz");
      const data = await res.json();
      const mapped: QuizQuestion[] = (data.questions || []).map((q: any) => ({
        id: q.question_number,
        question: q.question_text,
        options: Object.entries(q.options || {}).map(([label, text]) => ({ label, text: String(text) })),
        correct: q.correct_answer,
      }));
      setQuizId(id);
      setQuestions(mapped);
      setAnswers({});
      setCurrent(0);
      setPhase("doing");
    } catch (err: any) {
      alert(err.message || "Lỗi kết nối");
    } finally {
      setLoading(false);
    }
  };

  const deleteQuiz = async (id: string) => {
    try {
      const token = await getCurrentToken();
      const headers: Record<string, string> = {};
      if (token) headers["Authorization"] = `Bearer ${token}`;
      await fetch(`${API_BASE}/api/quiz/${id}`, {
        method: "DELETE",
        headers,
      });
      fetchQuizzes();
    } catch {}
  };

  const selectOption = (label: string) => {
    setAnswers((prev) => ({ ...prev, [current]: label }));
  };

  const isCorrect = (q: QuizQuestion) => answers[q.id - 1] === q.correct;
  const score = questions.filter((q) => isCorrect(q)).length;

  if (phase === "doing" || phase === "result") {
    const q = questions[current];
    const total = questions.length;
    const answered = Object.keys(answers).length;
    const done = answered >= total;
    const selected = answers[current];

    return (
      <div className="flex-1 flex flex-col h-full">
        <div className="flex-1 overflow-y-auto px-4 pt-4 pb-2 space-y-4">
          <div className="flex items-center justify-between mb-1">
            <h2 className="text-base font-bold text-surface-dark dark:text-white">
              {phase === "result" ? "Kết quả" : "Bài tập TOEIC"}
            </h2>
            <span className="text-xs text-slate-500 dark:text-neutral-400">
              {phase === "doing"
                ? `Câu ${current + 1}/${total}`
                : `${score}/${total} đúng`}
            </span>
          </div>

          <div className="w-full h-1.5 bg-slate-200 dark:bg-neutral-800 rounded-full overflow-hidden shadow-inner">
            <div
              className="h-full bg-gradient-to-r from-accent-400 to-accent rounded-full transition-all duration-500 ease-out"
              style={{
                width: `${phase === "result" ? 100 : ((current + 1) / total) * 100}%`,
              }}
            />
          </div>

          {phase === "result" ? (
            <div className="space-y-4">
              <div className="text-center py-8 space-y-2">
                <Award size={48} className="mx-auto text-accent" />
                <p className="text-3xl font-bold text-surface-dark dark:text-white">
                  {score}/{total}
                </p>
                <p className="text-sm text-slate-500 dark:text-neutral-400">
                  {score === total
                    ? "Xuất sắc! 🎉"
                    : score >= total * 0.8
                      ? "Giỏi! 👍"
                      : "Cố gắng hơn nhé! 💪"}
                </p>
              </div>

              {questions.map((q, i) => {
                const ua = answers[i];
                const cr = q.correct;
                const wrong = ua && ua !== cr;
                return (
                  <div
                    key={q.id}
                    className={`p-4 rounded-2xl border ${
                      wrong
                        ? "border-red-200 dark:border-red-800 bg-red-50 dark:bg-red-950/20"
                        : ua
                          ? "border-green-200 dark:border-green-800 bg-green-50 dark:bg-green-950/20"
                          : "border-slate-200 dark:border-neutral-800 bg-surface-card dark:bg-surface-card-dark"
                    }`}
                  >
                    <p className="text-sm font-medium mb-2 text-surface-dark dark:text-white">
                      {i + 1}. {q.question}
                    </p>
                    <div className="flex flex-wrap gap-1.5">
                      {q.options.map((o) => {
                        let cls =
                          "px-2.5 py-1 rounded-lg text-xs border ";
                        if (o.label === cr) {
                          cls +=
                            "border-green-400 bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-300";
                        } else if (o.label === ua && ua !== cr) {
                          cls +=
                            "border-red-400 bg-red-100 dark:bg-red-900/30 text-red-700 dark:text-red-300";
                        } else {
                          cls +=
                            "border-slate-200 dark:border-neutral-700 text-slate-500 dark:text-neutral-400";
                        }
                        return (
                          <span key={o.label} className={cls}>
                            {o.label}. {o.text}
                          </span>
                        );
                      })}
                    </div>
                    {wrong && (
                      <p className="text-xs text-red-600 dark:text-red-400 mt-2">
                        ❌ Đáp án đúng: {cr}
                      </p>
                    )}
                  </div>
                );
              })}

              <button
                onClick={() => {
                  setPhase("upload");
                  setFile(null);
                  setPreview(null);
                  setQuestions([]);
                  setCurrent(0);
                  setAnswers({});
                }}
                className="w-full py-3 bg-gradient-to-r from-accent to-accent-600 text-white rounded-xl font-medium text-sm hover:from-accent-600 hover:to-accent-700 transition-all duration-300 shadow-md shadow-accent/20 active:scale-[0.98]"
              >
                Làm bài mới
              </button>
            </div>
          ) : (
            <div className="space-y-4">
              <div className="bg-surface-card dark:bg-surface-card-dark rounded-2xl border border-slate-200 dark:border-neutral-800 p-5 space-y-4">
                <p className="text-sm font-medium text-surface-dark dark:text-white leading-relaxed">
                  {q.question}
                </p>
                <div className="space-y-2">
                  {q.options.map((o) => {
                    const isSelected = selected === o.label;
                    return (
                      <button
                        key={o.label}
                        onClick={() => selectOption(o.label)}
                        className={`w-full flex items-center gap-3 p-3 rounded-xl border text-left transition-all duration-200 hover:shadow-sm ${
                          isSelected
                            ? "border-accent bg-gradient-to-r from-accent/5 to-ocean-light dark:from-accent/10 dark:to-accent-800/20 text-accent font-medium shadow-sm"
                            : "border-slate-200 dark:border-neutral-700 text-surface-dark dark:text-white hover:border-accent/50 hover:bg-ocean-light/30 dark:hover:bg-accent-900/10"
                        }`}
                      >
                        <span
                          className={`w-7 h-7 rounded-full flex items-center justify-center text-xs font-bold shrink-0 ${
                            isSelected
                              ? "bg-accent text-white"
                              : "bg-slate-100 dark:bg-neutral-800 text-slate-500"
                          }`}
                        >
                          {o.label}
                        </span>
                        <span className="text-sm">{o.text}</span>
                      </button>
                    );
                  })}
                </div>
              </div>

              <div className="flex gap-3">
                <button
                  onClick={() => setCurrent((p) => Math.max(0, p - 1))}
                  disabled={current === 0}
                  className="flex-1 py-3 rounded-xl border border-slate-200 dark:border-neutral-700 text-sm font-medium text-surface-dark dark:text-white disabled:opacity-30 transition-all duration-200 hover:bg-ocean-light/50 dark:hover:bg-neutral-800 hover:shadow-sm"
                >
                  <ChevronLeft size={16} className="inline mr-1" />
                  Trước
                </button>
                {current < total - 1 ? (
                  <button
                    onClick={() =>
                      setCurrent((p) => Math.min(total - 1, p + 1))
                    }
                    className="flex-1 py-3 rounded-xl bg-gradient-to-r from-accent to-accent-600 text-white text-sm font-medium hover:from-accent-600 hover:to-accent-700 transition-all duration-200 shadow-md shadow-accent/20 active:scale-[0.98]"
                  >
                    Sau
                    <ChevronRight size={16} className="inline ml-1" />
                  </button>
                ) : (
                  <button
                    onClick={() => setPhase("result")}
                    disabled={!done}
                    className="flex-1 py-3 rounded-xl bg-gradient-to-r from-green-500 to-green-600 text-white text-sm font-medium hover:from-green-600 hover:to-green-700 transition-all duration-200 disabled:opacity-40 shadow-md shadow-green-500/20 active:scale-[0.98]"
                  >
                    <CheckCircle2 size={16} className="inline mr-1" />
                    Nộp bài
                  </button>
                )}
              </div>

              <div className="flex justify-center gap-1.5">
                {questions.map((_, i) => (
                  <button
                    key={i}
                    onClick={() => setCurrent(i)}
                    className={`w-6 h-1.5 rounded-full transition ${
                      i === current
                        ? "bg-accent w-8"
                        : answers[i]
                          ? "bg-accent/50"
                          : "bg-slate-300 dark:bg-neutral-700"
                    }`}
                  />
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    );
  }

  return (
    <div className="flex-1 flex flex-col px-4 pt-4 pb-4 space-y-5 overflow-y-auto">
      <div>
        <h2 className="text-xl font-bold text-surface-dark dark:text-white">
          Tạo Quiz
        </h2>
        <p className="text-sm text-slate-500 dark:text-neutral-400 mt-1">
          Tải lên ảnh hoặc PDF để tạo bài tập TOEIC
        </p>
      </div>

      <label
        onDragOver={(e) => e.preventDefault()}
        onDrop={(e) => {
          e.preventDefault();
          const f = e.dataTransfer.files?.[0];
          if (f) handleFile(f);
        }}
        className={`flex flex-col items-center justify-center gap-3 p-6 rounded-3xl border-2 border-dashed cursor-pointer transition-all duration-300 ${
          file
            ? "border-accent bg-accent/5 dark:bg-accent/10 shadow-sm shadow-accent/10"
            : "border-slate-300 dark:border-neutral-700 hover:border-accent/40 hover:bg-ocean-light/50 dark:hover:bg-accent-900/10 bg-surface-card dark:bg-surface-card-dark"
        }`}
      >
        <input
          ref={fileRef}
          type="file"
          accept="image/*,application/pdf"
          className="hidden"
          onChange={(e) => {
            const f = e.target.files?.[0];
            if (f) handleFile(f);
          }}
        />
        {file ? (
          <div className="text-center space-y-2" onClick={() => fileRef.current?.click()}>
            {preview ? (
              <img
                src={preview}
                alt="preview"
                className="max-h-32 rounded-xl mx-auto"
              />
            ) : (
              <FileText size={36} className="text-accent mx-auto" />
            )}
            <p className="text-sm font-medium text-accent">{file.name}</p>
            <p className="text-xs text-slate-400">Nhấn để đổi file</p>
          </div>
        ) : (
          <>
            <div className="w-12 h-12 rounded-2xl bg-accent/10 flex items-center justify-center">
              <Upload size={22} className="text-accent" />
            </div>
            <p className="text-sm text-surface-dark dark:text-white font-medium">
              Nhấn để tải lên hoặc kéo thả file vào đây
            </p>
            <p className="text-xs text-slate-400">Hỗ trợ: PNG, JPG, PDF</p>
          </>
        )}
      </label>

      <div className="flex gap-3">
        <div className="flex-1">
          <label className="text-xs font-medium text-slate-500 dark:text-neutral-400 mb-1 block">Loại câu</label>
          <select
            value={partType}
            onChange={(e) => setPartType(e.target.value)}
            className="w-full p-2.5 rounded-xl bg-surface-card dark:bg-surface-card-dark border border-slate-200 dark:border-neutral-700 text-sm text-surface-dark dark:text-white outline-none focus:border-accent focus:ring-1 focus:ring-accent/30 transition-all duration-200"
          >
            <option value="both">Cả hai (Part 5 & 6)</option>
            <option value="5">Điền từ (Part 5)</option>
            <option value="6">Trắc nghiệm (Part 6)</option>
          </select>
        </div>
        <div className="w-24">
          <label className="text-xs font-medium text-slate-500 dark:text-neutral-400 mb-1 block">Số câu</label>
          <input
            type="text"
            inputMode="numeric"
            pattern="[0-9]*"
            value={numInput}
            onChange={(e) => {
              const raw = e.target.value;
              if (raw === "" || /^\d+$/.test(raw)) setNumInput(raw);
            }}
            className="w-full p-2.5 rounded-xl bg-surface-card dark:bg-surface-card-dark border border-slate-200 dark:border-neutral-700 text-sm text-surface-dark dark:text-white outline-none focus:border-accent focus:ring-1 focus:ring-accent/30 transition-all duration-200"
          />
        </div>
      </div>

      <button
        onClick={handleGenerate}
        disabled={!file || loading}
        className="w-full py-3 bg-gradient-to-r from-accent to-accent-600 text-white rounded-2xl font-medium text-sm hover:from-accent-600 hover:to-accent-700 transition-all duration-300 disabled:opacity-40 disabled:cursor-not-allowed flex items-center justify-center gap-2 shadow-md shadow-accent/20 hover:shadow-lg hover:shadow-accent/30 active:scale-[0.98]"
      >
        {loading ? (
          <>
            <Loader2 size={18} className="animate-spin" />
            Đang tạo quiz...
          </>
        ) : (
          <>
            <ClipboardCheck size={18} />
            Tạo quiz
          </>
        )}
      </button>

      {savedQuizzes.length > 0 && (
        <div className="space-y-3">
          <h3 className="text-sm font-semibold text-slate-500 dark:text-neutral-400 uppercase tracking-wider">
            Quiz đã tạo
          </h3>
          <div className="space-y-2">
            {savedQuizzes.map((sq) => (
              <div
                key={sq.id}
                className="flex items-center gap-3 p-3 rounded-2xl bg-surface-card dark:bg-surface-card-dark border border-slate-200 dark:border-neutral-800 hover:shadow-md hover:border-accent/20 transition-all duration-300 hover:-translate-y-0.5"
              >
                <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-accent to-accent-600 flex items-center justify-center text-white shrink-0 shadow-sm">
                  <ClipboardCheck size={18} />
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-surface-dark dark:text-white truncate">
                    {sq.title}
                  </p>
                  <p className="text-xs text-slate-500 dark:text-neutral-400">
                    {sq.date} · {sq.part_type === "both" ? "Cả hai" : sq.part_type === "5" ? "Điền từ" : "Trắc nghiệm"} · {sq.total} câu
                  </p>
                </div>
                <button
                  onClick={() => startQuiz(sq.id)}
                  className="px-3 py-1.5 rounded-lg bg-accent text-white text-xs font-medium hover:bg-accent-600 transition-all duration-200 shadow-sm"
                >
                  Làm lại
                </button>
                <button
                  onClick={() => deleteQuiz(sq.id)}
                  className="p-1.5 text-slate-400 hover:text-red-500 transition"
                >
                  <X size={14} />
                </button>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

function AuthModal({ onClose }: { onClose?: () => void }) {
  const { signInWithEmail, register } = useAuth();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [userCode, setUserCode] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState<string | null>(null);

  const resetForm = () => {
    setUserCode("");
    setDisplayName("");
    setPassword("");
    setConfirmPassword("");
    setError(null);
  };

  const switchMode = (m: "login" | "register") => {
    resetForm();
    setMode(m);
  };

  const handleLogin = async () => {
    setError(null);
    const err = await signInWithEmail(userCode, password);
    if (err) setError(err);
  };

  const handleRegister = async () => {
    setError(null);
    if (password !== confirmPassword) {
      setError("Mật khẩu xác nhận không khớp");
      return;
    }
    if (userCode.length < 3) {
      setError("Tên đăng nhập phải có ít nhất 3 ký tự");
      return;
    }
    if (password.length < 6) {
      setError("Mật khẩu phải có ít nhất 6 ký tự");
      return;
    }
    const err = await register(userCode, password, displayName || undefined);
    if (err) setError(err);
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 px-4">
      <div className="w-full max-w-sm rounded-3xl bg-white dark:bg-neutral-900 p-6 space-y-5 shadow-2xl border border-slate-100 dark:border-neutral-800 animate-bounce-in">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-bold text-surface-dark dark:text-white">
            {mode === "login" ? "Đăng nhập" : "Đăng ký"}
          </h2>
          {onClose && (
            <button onClick={onClose} className="text-slate-400 hover:text-red-500">
              <X size={20} />
            </button>
          )}
        </div>

        <div className="space-y-3">
          <input
            type="text"
            placeholder="Tên đăng nhập"
            value={userCode}
            onChange={(e) => setUserCode(e.target.value)}
            className="w-full p-3 rounded-xl bg-surface-card dark:bg-surface-card-dark border border-slate-200 dark:border-neutral-700 text-sm text-surface-dark dark:text-white outline-none focus:border-accent focus:ring-1 focus:ring-accent/30 transition-all duration-200"
          />

          {mode === "register" && (
            <input
              type="text"
              placeholder="Tên hiển thị (không bắt buộc)"
              value={displayName}
              onChange={(e) => setDisplayName(e.target.value)}
              className="w-full p-3 rounded-xl bg-surface-card dark:bg-surface-card-dark border border-slate-200 dark:border-neutral-700 text-sm text-surface-dark dark:text-white outline-none focus:border-accent focus:ring-1 focus:ring-accent/30 transition-all duration-200"
            />
          )}

          <input
            type="password"
            placeholder="Mật khẩu"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && mode === "login") handleLogin();
              if (e.key === "Enter" && mode === "register" && confirmPassword) handleRegister();
            }}
            className="w-full p-3 rounded-xl bg-surface-card dark:bg-surface-card-dark border border-slate-200 dark:border-neutral-700 text-sm text-surface-dark dark:text-white outline-none focus:border-accent focus:ring-1 focus:ring-accent/30 transition-all duration-200"
          />

          {mode === "register" && (
            <input
              type="password"
              placeholder="Xác nhận mật khẩu"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleRegister()}
              className="w-full p-3 rounded-xl bg-surface-card dark:bg-surface-card-dark border border-slate-200 dark:border-neutral-700 text-sm text-surface-dark dark:text-white outline-none focus:border-accent focus:ring-1 focus:ring-accent/30 transition-all duration-200"
            />
          )}

          {error && <p className="text-xs text-red-500">{error}</p>}

          <button
            onClick={mode === "login" ? handleLogin : handleRegister}
            className="w-full py-3 bg-gradient-to-r from-accent to-accent-600 text-white rounded-xl font-medium text-sm hover:from-accent-600 hover:to-accent-700 transition-all duration-200 shadow-md shadow-accent/20 active:scale-[0.98]"
          >
            {mode === "login" ? "Đăng nhập" : "Đăng ký"}
          </button>
        </div>

        <div className="text-center">
          <button
            onClick={() => switchMode(mode === "login" ? "register" : "login")}
            className="text-xs text-accent hover:underline"
          >
            {mode === "login"
              ? "Chưa có tài khoản? Đăng ký"
              : "Đã có tài khoản? Đăng nhập"}
          </button>
        </div>
      </div>
    </div>
  );
}

function AppContent() {
  const { userCode, loading, signOut, getCurrentToken } = useAuth();
  const [activeTab, setActiveTab] = useState<Tab>("home");
  const [showLogin, setShowLogin] = useState(false);
  const [chatSessions, setChatSessions] = useState<ChatSession[]>([]);
  const [activeSessionId, setActiveSessionId] = useState<string>("");
  const [chatMessages, setChatMessages] = useState<ChatMsg[]>([]);
  const [showSessionList, setShowSessionList] = useState(false);
  const [renamingId, setRenamingId] = useState<string | null>(null);
  const [editTitle, setEditTitle] = useState("");
  const initDoneRef = useRef(false);

  useEffect(() => {
    if (!loading && !userCode) setShowLogin(true);
    else setShowLogin(false);
  }, [userCode, loading]);

  useEffect(() => {
    if (loading || !userCode || initDoneRef.current) return;
    initDoneRef.current = true;
    fetchAndInitSessions();
  }, [userCode, loading]);

  const fetchAndInitSessions = async () => {
    const token = await getCurrentToken();
    try {
      const res = await fetch(`${API_BASE}/api/sessions/`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) throw new Error();
      const data = await res.json();
      const sessions = (data.sessions || []).map((s: any) => ({
        id: s.id,
        title: s.title || "Trò chuyện mới",
        messages: [] as ChatMsg[],
        createdAt: new Date(s.updated_at || s.created_at),
      }));
      setChatSessions(sessions);
      if (sessions.length > 0) {
        const savedId = localStorage.getItem("active_session_id");
        const target = savedId ? sessions.find((s: any) => s.id === savedId) : null;
        const chosen = target || sessions[0];
        if (!target) localStorage.removeItem("active_session_id");
        setActiveSessionId(chosen.id);
        loadSessionMessages(chosen.id, token!);
      } else {
        createSessionViaApi(token!);
      }
    } catch {
      const id = generateId();
      localStorage.setItem("active_session_id", id);
      setChatSessions([{ id, title: "Trò chuyện mới", messages: [], createdAt: new Date() }]);
      setActiveSessionId(id);
      setChatMessages([createWelcomeMsg()]);
    }
  };

  const loadSessionMessages = async (sessionId: string, token?: string) => {
    if (!token) token = (await getCurrentToken()) || undefined;
    try {
      const res = await fetch(`${API_BASE}/api/sessions/${sessionId}`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) throw new Error();
      const data = await res.json();
      const msgs: ChatMsg[] = [];
      for (const item of data.messages || []) {
        msgs.push({
          role: "user",
          content: item.extracted_text || item.question || "",
          timestamp: new Date(item.created_at),
        });
        msgs.push({
          role: "assistant",
          content: item.answer?.answer || "",
          structured: item.answer?.structured,
          timestamp: new Date(item.created_at),
        });
      }
      setChatMessages(msgs.length > 0 ? msgs : [createWelcomeMsg()]);
    } catch {
      setChatMessages([createWelcomeMsg()]);
    }
  };

  const createSessionViaApi = async (token?: string) => {
    if (!token) token = (await getCurrentToken()) || undefined;
    try {
      const res = await fetch(`${API_BASE}/api/sessions/`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) throw new Error();
      const d = await res.json();
      const newSession: ChatSession = {
        id: d.id,
        title: "Trò chuyện mới",
        messages: [],
        createdAt: new Date(),
      };
      localStorage.setItem("active_session_id", d.id);
      setChatSessions((prev) => [newSession, ...prev]);
      setActiveSessionId(d.id);
      setChatMessages([createWelcomeMsg()]);
    } catch {
      const id = generateId();
      localStorage.setItem("active_session_id", id);
      setChatSessions((prev) => [{ id, title: "Trò chuyện mới", messages: [], createdAt: new Date() }, ...prev]);
      setActiveSessionId(id);
      setChatMessages([createWelcomeMsg()]);
    }
  };

  const createNewSession = useCallback(() => {
    createSessionViaApi();
    setShowSessionList(false);
  }, []);

  const selectSession = useCallback(
    async (id: string) => {
      localStorage.setItem("active_session_id", id);
      setActiveSessionId(id);
      setShowSessionList(false);
      setChatMessages([{ role: "assistant", content: "Đang tải...", timestamp: new Date() }]);
      await loadSessionMessages(id);
    },
    []
  );

  const updateSessionTitle = useCallback(
    async (newTitle: string) => {
      if (!activeSessionId) return;
      setChatSessions((prev) =>
        prev.map((s) => (s.id === activeSessionId ? { ...s, title: newTitle } : s))
      );
      const token = await getCurrentToken();
      fetch(`${API_BASE}/api/sessions/${activeSessionId}?title=${encodeURIComponent(newTitle)}`, {
        method: "PATCH",
        headers: { Authorization: `Bearer ${token}` },
      }).catch(() => {});
    },
    [activeSessionId]
  );

  const welcomeMsg = createWelcomeMsg();

  const tabs: { key: Tab; label: string; icon: React.ReactNode }[] = [
    { key: "home", label: "Trang chủ", icon: <Home size={20} /> },
    { key: "chat", label: "Trò chuyện", icon: <MessageCircle size={20} /> },
    { key: "quiz", label: "Quiz", icon: <ClipboardCheck size={20} /> },
  ];

  if (loading) {
    return (
      <div className="h-screen flex items-center justify-center bg-surface dark:bg-surface-dark">
        <Loader2 size={32} className="animate-spin text-accent" />
      </div>
    );
  }

  return (
    <div className="h-screen flex flex-col md:flex-row bg-surface dark:bg-surface-dark text-surface-dark dark:text-white overflow-hidden">
      {/* Desktop sidebar */}
      <div className="hidden md:flex md:flex-col md:w-56 md:shrink-0 md:border-r md:border-slate-200 dark:border-neutral-800 md:bg-surface-card dark:md:bg-surface-card-dark md:p-3">
        <div className="px-3 py-6 rounded-2xl bg-gradient-to-br from-accent to-accent-700 mb-3 shadow-md shadow-accent/20 flex items-center gap-3">
          <img src="/icons/toucan.png" alt="Toeic Bird" className="w-10 h-10 rounded-full object-cover ring-2 ring-white/20" />
          <div>
            <h1 className="text-xl font-bold text-white">Toeic Bird</h1>
            <p className="text-xs text-white/70 mt-1">Gia sư TOEIC cá nhân</p>
          </div>
        </div>
        <div className="flex flex-col gap-0.5">
          {tabs.map((t) => (
            <button
              key={t.key}
              onClick={() => setActiveTab(t.key)}
              className={`flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all duration-200 ${
                activeTab === t.key
                  ? "bg-gradient-to-r from-accent/10 to-ocean-light dark:from-accent/20 dark:to-accent-800/30 text-accent font-semibold shadow-sm"
                  : "text-slate-500 dark:text-neutral-400 hover:bg-ocean-light dark:hover:bg-neutral-800 hover:text-surface-dark dark:hover:text-white"
              }`}
            >
              {t.icon}
              <span>{t.label}</span>
            </button>
          ))}
        </div>
        <div className="flex-1" />
        {userCode && (
          <button
            onClick={signOut}
            className="flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium text-slate-500 dark:text-neutral-400 hover:bg-red-50 dark:hover:bg-red-950/20 hover:text-red-500 transition"
          >
            <LogIn size={20} />
            <span>Đăng xuất</span>
          </button>
        )}
      </div>

      {/* Main content */}
      <div className="flex-1 flex flex-col min-w-0 max-w-lg md:max-w-none mx-auto md:mx-0 w-full relative">
        {/* Sessions panel overlay */}
        {showSessionList && (
          <>
            <div
              className="md:hidden fixed inset-0 bg-black/50 z-30"
              onClick={() => setShowSessionList(false)}
            />
            <div className="absolute inset-0 z-40 flex pointer-events-none">
              <div className="w-72 bg-surface dark:bg-surface-dark border-r border-slate-200 dark:border-neutral-800 flex flex-col overflow-hidden pointer-events-auto shadow-2xl animate-slide-in-left">
                <div className="flex items-center justify-between p-4 border-b border-slate-200 dark:border-neutral-800 bg-gradient-to-r from-ocean-light/80 to-white dark:from-accent-900/30 dark:to-surface-dark">
                  <h2 className="font-bold text-sm text-surface-dark dark:text-white">
                    Lịch sử trò chuyện
                  </h2>
                  <button
                    onClick={() => setShowSessionList(false)}
                    className="p-1 text-slate-400 hover:text-red-500 transition rounded-lg hover:bg-red-50 dark:hover:bg-red-950/20"
                  >
                    <X size={18} />
                  </button>
                </div>
                <div className="flex-1 overflow-y-auto p-2 space-y-1">
                  {chatSessions.length === 0 && (
                    <p className="text-xs text-slate-400 text-center py-8">
                      Chưa có cuộc trò chuyện nào
                    </p>
                  )}
                  {chatSessions.map((s) => (
                    <div
                      key={s.id}
                      className={`group flex items-center gap-1 p-3 rounded-xl text-sm transition-all duration-200 ${
                        s.id === activeSessionId
                          ? "bg-gradient-to-r from-accent/10 to-ocean-light dark:from-accent/20 dark:to-accent-800/30"
                          : "hover:bg-ocean-light/50 dark:hover:bg-neutral-800 hover:shadow-sm"
                      }`}
                    >
                      {renamingId === s.id ? (
                        <input
                          autoFocus
                          value={editTitle}
                          onChange={(e) => setEditTitle(e.target.value)}
                          onKeyDown={(e) => {
                            if (e.key === "Enter") {
                              setChatSessions((prev) =>
                                prev.map((x) => x.id === s.id ? { ...x, title: editTitle } : x)
                              );
                              setRenamingId(null);
                              getCurrentToken().then((token) => {
                                fetch(`${API_BASE}/api/sessions/${s.id}?title=${encodeURIComponent(editTitle)}`, {
                                  method: "PATCH",
                                  headers: { Authorization: `Bearer ${token}` },
                                }).catch(() => {});
                              });
                            }
                            if (e.key === "Escape") setRenamingId(null);
                          }}
                          onBlur={() => setRenamingId(null)}
                          className="flex-1 bg-transparent border-b border-accent outline-none text-sm font-medium text-surface-dark dark:text-white"
                        />
                      ) : (
                        <button
                          onClick={() => selectSession(s.id)}
                          className="flex-1 text-left"
                        >
                          <p className="font-medium truncate text-surface-dark dark:text-white">
                            {s.title}
                          </p>
                          <p className="text-xs text-slate-500 mt-0.5">
                            {s.createdAt.toLocaleDateString("vi-VN")}
                          </p>
                        </button>
                      )}
                      <button
                        onClick={() => {
                          setRenamingId(s.id);
                          setEditTitle(s.title);
                        }}
                        className="shrink-0 p-1.5 text-slate-400 hover:text-accent opacity-0 group-hover:opacity-100 transition rounded-lg hover:bg-accent/10"
                        title="Đổi tên"
                      >
                        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                          <path d="M17 3a2.85 2.85 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5Z" />
                        </svg>
                      </button>
                    </div>
                  ))}
                </div>
                <div className="p-2 border-t border-slate-200 dark:border-neutral-800">
                  <button
                    onClick={createNewSession}
                    className="w-full flex items-center gap-2 justify-center py-2.5 rounded-xl text-sm font-medium text-white bg-gradient-to-r from-accent to-accent-600 hover:from-accent-600 hover:to-accent-700 transition-all duration-200 shadow-sm active:scale-[0.98]"
                  >
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                      <line x1="12" y1="5" x2="12" y2="19" />
                      <line x1="5" y1="12" x2="19" y2="12" />
                    </svg>
                    Trò chuyện mới
                  </button>
                </div>
              </div>
              <div className="flex-1 pointer-events-auto" onClick={() => setShowSessionList(false)} />
            </div>
          </>
        )}
        {showLogin && <AuthModal />}
        {activeTab === "home" && <HomeTab onStartChat={() => setActiveTab("chat")} />}
        {activeTab === "chat" && (
          <ChatTab
            messages={chatMessages}
            setMessages={setChatMessages}
            onNewChat={createNewSession}
            onToggleSessions={() => setShowSessionList((v) => !v)}
            sessionId={activeSessionId}
            onTitleChange={updateSessionTitle}
          />
        )}
        {activeTab === "quiz" && <QuizTab />}
      </div>

      {/* Mobile bottom tab bar */}
      <div className="md:hidden tab-bar bg-white/80 dark:bg-black/80 border-t border-slate-200 dark:border-neutral-800">
        <div className="flex max-w-lg mx-auto">
          {tabs.map((t) => (
            <button
              key={t.key}
              onClick={() => setActiveTab(t.key)}
              className={`flex-1 flex flex-col items-center gap-0.5 py-2.5 transition ${
                activeTab === t.key
                  ? "text-accent"
                  : "text-slate-400 dark:text-neutral-500"
              }`}
            >
              {t.icon}
              <span className="text-[10px] font-medium">{t.label}</span>
            </button>
          ))}
          {userCode && (
            <button
              onClick={signOut}
              className="flex flex-col items-center gap-0.5 py-2.5 text-slate-400 dark:text-neutral-500 hover:text-red-500 transition"
              title={userCode}
            >
              <LogIn size={20} />
              <span className="text-[10px] font-medium">Thoát</span>
            </button>
          )}
        </div>
      </div>
    </div>
  );
}

export default function App() {
  return (
    <ThemeProvider>
      <AuthProvider>
        <AppContent />
      </AuthProvider>
    </ThemeProvider>
  );
}
