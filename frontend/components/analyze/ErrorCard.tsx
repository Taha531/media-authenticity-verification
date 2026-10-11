export default function ErrorCard({
  title = "No verdict", message, onReset,
}: { title?: string; message: string; onReset: () => void }) {
  return (
    <div role="alert" className="card border-l-4 border-l-verdict-uncertain p-6">
      <h2 className="text-xl font-extrabold">{title}</h2>
      <p className="mt-2 text-ink-muted">{message}</p>
      <p className="mt-2 text-sm text-ink-muted">No verdict is shown rather than a guess.</p>
      <button type="button" onClick={onReset} className="btn-ghost focus-ring mt-4">Try another file</button>
    </div>
  );
}
