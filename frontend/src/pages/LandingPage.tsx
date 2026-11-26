import { Hero } from './landing/Hero';
import { Capabilities } from './landing/Capabilities';
import { Pipeline } from './landing/Pipeline';
import { Evaluation } from './landing/Evaluation';
import { Optimizer } from './landing/Optimizer';
import { Architecture } from './landing/Architecture';
import { Security } from './landing/Security';
import { Demos } from './landing/Demos';
import { ClosingCta } from './landing/ClosingCta';

export function LandingPage() {
  return (
    <>
      <Hero />
      <Capabilities />
      <Pipeline />
      <Evaluation />
      <Optimizer />
      <Architecture />
      <Security />
      <Demos />
      <ClosingCta />
    </>
  );
}
