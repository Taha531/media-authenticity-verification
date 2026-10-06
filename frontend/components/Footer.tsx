export default function Footer() {
  return (
    <footer className="mt-auto w-full border-t border-slate-200 bg-white py-4">
      <p className="text-center text-sm text-slate-500">
        © {new Date().getFullYear()} PESU-ISFCR. All rights reserved.
      </p>
    </footer>
  );
}
