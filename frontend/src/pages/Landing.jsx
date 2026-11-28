import { Link } from "react-router-dom";
import SampleFeedbackCard from "../components/SampleFeedbackCard.jsx";

const steps = [
  { title: "Select question", text: "Pick a question from the question bank." },
  { title: "Submit answer", text: "Type your answer or upload a PDF, DOCX or TXT file." },
  { title: "AI evaluates", text: "Your answer is checked against the key concepts." },
  { title: "Get feedback", text: "See strengths, gaps and AI-recommended marks." },
];

const features = [
  { icon: "📚", title: "Question Bank", text: "Practice questions, each with a rubric of key concepts." },
  { icon: "⚡", title: "Automated Evaluation", text: "Concept-by-concept checking in seconds, powered by Amazon Bedrock." },
  { icon: "📝", title: "Feedback Reports", text: "Evidence, strengths and clear improvements for every answer." },
  { icon: "📈", title: "Dashboard", text: "Track your history, concept coverage and most-missed topics." },
];

// Landing page shown at "/".
export default function Landing() {
  return (
    <>
      {/* Hero */}
      <section className="bg-gradient-to-b from-indigo-50 to-slate-50">
        <div className="mx-auto grid max-w-6xl items-center gap-12 px-4 py-16 md:grid-cols-2 md:py-24">
          <div>
            <h1 className="text-4xl font-extrabold leading-tight tracking-tight sm:text-5xl">
              Write better answers with <span className="text-indigo-600">instant AI feedback</span>
            </h1>
            <p className="mt-5 max-w-lg text-lg text-slate-600">
              Submit a descriptive answer and see which key concepts you covered, what you missed and how to
              improve. Marks are AI-recommended; your teacher makes the final call.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link
                to="/questions"
                className="rounded-lg bg-indigo-600 px-6 py-3 font-semibold text-white shadow hover:bg-indigo-700"
              >
                Start Practicing
              </Link>
              <a href="#how-it-works" className="rounded-lg border border-slate-300 px-6 py-3 font-semibold hover:bg-white">
                How it works
              </a>
            </div>
          </div>
          <div className="flex justify-center md:justify-end">
            <SampleFeedbackCard />
          </div>
        </div>
      </section>

      {/* How it works */}
      <section id="how-it-works" className="mx-auto max-w-6xl scroll-mt-16 px-4 py-16">
        <h2 className="text-center text-3xl font-bold">How it works</h2>
        <ol className="mt-10 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {steps.map((s, i) => (
            <li key={s.title} className="rounded-xl border border-slate-200 bg-white p-6">
              <span className="flex h-9 w-9 items-center justify-center rounded-full bg-indigo-600 font-bold text-white">
                {i + 1}
              </span>
              <h3 className="mt-4 font-semibold">{s.title}</h3>
              <p className="mt-1 text-sm text-slate-600">{s.text}</p>
            </li>
          ))}
        </ol>
      </section>

      {/* Features */}
      <section className="bg-white">
        <div className="mx-auto max-w-6xl px-4 py-16">
          <h2 className="text-center text-3xl font-bold">Everything you need to improve</h2>
          <div className="mt-10 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
            {features.map((f) => (
              <div key={f.title} className="rounded-xl border border-slate-200 bg-slate-50 p-6">
                <div className="text-3xl" aria-hidden="true">{f.icon}</div>
                <h3 className="mt-3 font-semibold">{f.title}</h3>
                <p className="mt-1 text-sm text-slate-600">{f.text}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Closing call to action */}
      <section className="mx-auto max-w-6xl px-4 py-16 text-center">
        <h2 className="text-2xl font-bold">Ready to try it?</h2>
        <Link
          to="/questions"
          className="mt-5 inline-block rounded-lg bg-indigo-600 px-6 py-3 font-semibold text-white hover:bg-indigo-700"
        >
          Start Practicing
        </Link>
      </section>
    </>
  );
}
