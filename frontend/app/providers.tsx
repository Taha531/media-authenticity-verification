"use client";
import { MotionConfig } from "motion/react";

export default function Providers({ children }: { children: React.ReactNode }) {
  // "user": every motion animation is skipped when the OS asks for reduced motion
  return <MotionConfig reducedMotion="user">{children}</MotionConfig>;
}
