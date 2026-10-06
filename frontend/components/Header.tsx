export default function Header() {
  return (
    <header className="w-full border-b border-slate-200 bg-white">
      <div className="mx-auto flex max-w-5xl items-center justify-between gap-4 px-6 py-4">
        <img
          src="/pesu.png"
          alt="PES University"
          className="h-12 w-auto object-contain"
        />
        <h1 className="text-center text-xl font-semibold tracking-tight text-slate-800 sm:text-2xl">
          Media Authenticity Verification
        </h1>
        <img
          src="/pesu-isfcr.png"
          alt="PESU ISFCR"
          className="h-12 w-auto object-contain"
        />
      </div>
    </header>
  );
}
