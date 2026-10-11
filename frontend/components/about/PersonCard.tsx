"use client";
/* eslint-disable @next/next/no-img-element -- local team photos of unknown size */
import { useState } from "react";
import { motion } from "motion/react";

const initials = (name: string) =>
  name.split(" ").filter((w) => !/^(ms|mr|mrs|dr|prof)\.?$/i.test(w)).map((w) => w[0]).slice(0, 2).join("");

export default function PersonCard({ name, photo, large = false }: { name: string; photo: string; large?: boolean }) {
  const [failed, setFailed] = useState(false);
  const size = large ? "h-36 w-36" : "h-28 w-28";
  return (
    <motion.div whileHover={{ y: -6 }} className="card flex h-full flex-col items-center gap-4 p-6 text-center">
      <div className={`${size} overflow-hidden rounded-full ring-4 ring-brand-orange/30`}>
        {failed ? (
          <div className="grid h-full w-full place-items-center bg-navy-900 text-3xl font-extrabold text-white">
            {initials(name)}
          </div>
        ) : (
          <img src={photo} alt={name} onError={() => setFailed(true)} className="h-full w-full object-cover" />
        )}
      </div>
      <p className={`font-extrabold ${large ? "text-xl" : "text-lg"}`}>{name}</p>
    </motion.div>
  );
}
