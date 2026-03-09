<script setup>
import { useRouter } from "vue-router";

const router = useRouter();

const actionCards = [
  {
    title: "Manage Availabilities",
    subtitle: "Set open slots and booking windows",
    route: "/doctor/availabilities",
    tone: "teal",
  },
  {
    title: "Upcoming Appointments",
    subtitle: "Track today and upcoming patient flow",
    route: "/doctor/appointments",
    tone: "blue",
  },
  {
    title: "Update Prescriptions",
    subtitle: "Add or revise medication advice",
    route: "/doctor/prescriptions",
    tone: "amber",
  },
  {
    title: "Treatment History",
    subtitle: "Review diagnosis and clinical notes",
    route: "/doctor/treatments",
    tone: "rose",
  },
];

const openRoute = (route) => {
  router.push(route);
};
</script>

<template>
  <section class="doctor-shell">
    <div class="ambient-layer" aria-hidden="true"></div>

    <header class="hero-card">
      <p class="kicker">Clinician Workspace</p>
      <h1>Doctor Dashboard</h1>
      <p class="hero-copy">
        Manage appointments, treatment updates, prescriptions, and payouts from
        one focused control center.
      </p>
    </header>

    <div class="actions-grid">
      <button
        v-for="card in actionCards"
        :key="card.route"
        class="action-card"
        :class="`tone-${card.tone}`"
        @click="openRoute(card.route)"
      >
        <span class="card-title">{{ card.title }}</span>
        <span class="card-subtitle">{{ card.subtitle }}</span>
      </button>
    </div>

    <div class="scratch-row">
      <button class="scratch-button" @click="openRoute('/doctor/payments')">
        Payments and Performance (Scratch Practice)
      </button>
    </div>
  </section>
</template>

<style scoped>
.doctor-shell {
  --bg-top: #f2f8f6;
  --bg-bottom: #e6eef8;
  --panel: #ffffffde;
  --text-main: #18212b;
  --text-soft: #5c6673;
  --shadow-soft: 0 10px 26px rgba(21, 47, 76, 0.12);
  --shadow-card: 0 8px 18px rgba(18, 41, 66, 0.1);
  --radius-lg: 18px;
  --radius-md: 14px;

  position: relative;
  overflow: hidden;
  padding: 1.25rem;
  border-radius: var(--radius-lg);
  background: linear-gradient(160deg, var(--bg-top), var(--bg-bottom));
  color: var(--text-main);
  font-family: "Sora", "Manrope", "Segoe UI", sans-serif;
}

.ambient-layer {
  position: absolute;
  inset: -40% -30% auto auto;
  width: 380px;
  height: 380px;
  border-radius: 50%;
  background: radial-gradient(
    circle,
    rgba(11, 153, 142, 0.2),
    rgba(11, 153, 142, 0)
  );
  pointer-events: none;
}

.hero-card {
  position: relative;
  z-index: 1;
  background: var(--panel);
  border: 1px solid rgba(23, 56, 81, 0.08);
  border-radius: var(--radius-lg);
  padding: 1.15rem;
  box-shadow: var(--shadow-soft);
  animation: fade-slide 320ms ease-out;
}

.kicker {
  margin: 0;
  font-size: 0.72rem;
  letter-spacing: 0.09em;
  text-transform: uppercase;
  color: #0b998e;
  font-weight: 700;
}

h1 {
  margin: 0.4rem 0 0.25rem;
  font-size: clamp(1.35rem, 2vw, 1.9rem);
  line-height: 1.2;
}

.hero-copy {
  margin: 0;
  color: var(--text-soft);
  font-size: 0.95rem;
  max-width: 64ch;
}

.actions-grid {
  position: relative;
  z-index: 1;
  margin-top: 1rem;
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
  gap: 0.75rem;
}

.action-card {
  text-align: left;
  border: none;
  border-radius: var(--radius-md);
  padding: 0.95rem;
  cursor: pointer;
  box-shadow: var(--shadow-card);
  transition:
    transform 160ms ease,
    box-shadow 160ms ease,
    filter 160ms ease;
  color: #112130;
  background: #ffffff;
}

.action-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 10px 24px rgba(14, 39, 62, 0.16);
  filter: saturate(1.05);
}

.action-card:active {
  transform: translateY(0);
}

.card-title {
  display: block;
  font-weight: 700;
  font-size: 0.96rem;
}

.card-subtitle {
  display: block;
  margin-top: 0.3rem;
  color: #4f5f70;
  font-size: 0.84rem;
}

.tone-teal {
  background: linear-gradient(145deg, #e9fbf8, #d9f4f0);
}

.tone-blue {
  background: linear-gradient(145deg, #eaf3ff, #dce9ff);
}

.tone-amber {
  background: linear-gradient(145deg, #fff7e8, #ffefcf);
}

.tone-rose {
  background: linear-gradient(145deg, #fff0f1, #ffe0e5);
}

.scratch-row {
  position: relative;
  z-index: 1;
  margin-top: 0.8rem;
  display: flex;
  justify-content: flex-end;
}

.scratch-button {
  border: 1px dashed rgba(17, 33, 48, 0.35);
  background: #ffffffb3;
  color: #1b2f42;
  border-radius: 10px;
  padding: 0.55rem 0.8rem;
  font-size: 0.8rem;
  font-weight: 600;
  letter-spacing: 0.02em;
  cursor: pointer;
  transition:
    background-color 140ms ease,
    border-color 140ms ease;
}

.scratch-button:hover {
  background: #fff;
  border-color: rgba(17, 33, 48, 0.7);
}

@keyframes fade-slide {
  from {
    opacity: 0;
    transform: translateY(6px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

@media (max-width: 6400px) {
  .doctor-shell {
    padding: 0.9rem;
  }

  .hero-card {
    padding: 0.95rem;
  }

  .scratch-row {
    justify-content: stretch;
  }

  .scratch-button {
    width: 100%;
  }
}
</style>
