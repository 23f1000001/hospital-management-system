<script setup>
import { computed, onMounted, ref } from "vue";

const apiBase = "http://127.0.0.1:5000";

const loading = ref(false);
const errorMessage = ref("");
const infoMessage = ref("");

const patientId = ref(null);
const appointments = ref([]);
const doctors = ref([]);
const treatmentByAppointment = ref({});

function getLoggedInUser() {
  const raw = localStorage.getItem("user");
  if (!raw) return null;
  try {
    return JSON.parse(raw);
  } catch {
    return null;
  }
}

async function resolvePatientId() {
  const user = getLoggedInUser();
  if (!user?.id) {
    errorMessage.value = "User session not found. Please login again.";
    return;
  }

  try {
    const res = await fetch(`${apiBase}/api/patient/by-user/${user.id}`);
    const data = await res.json();
    if (!res.ok) {
      patientId.value = user.id;
      infoMessage.value = "Using user id fallback for patient mapping.";
      return;
    }
    patientId.value = data.patient_id;
  } catch {
    patientId.value = user.id;
    infoMessage.value = "Using user id fallback for patient mapping.";
  }
}

async function fetchDoctors() {
  try {
    const res = await fetch(`${apiBase}/api/admin/doctorinfo`);
    const data = await res.json();
    if (!res.ok) return;
    doctors.value = Array.isArray(data) ? data : [];
  } catch {
    // Non-critical for treatments page; fallback labels still work.
  }
}

async function fetchAppointments() {
  if (!patientId.value) return;

  const res = await fetch(
    `${apiBase}/api/appointment/list/patient/${patientId.value}`,
  );
  const data = await res.json();
  if (!res.ok) {
    throw new Error(data.error || data.msg || "Failed to fetch appointments");
  }

  appointments.value = Array.isArray(data) ? data : [];
}

const completedAppointments = computed(() => {
  return [...appointments.value]
    .filter((appt) => appt.status === "completed")
    .sort((a, b) =>
      `${b.date} ${b.time_slot}`.localeCompare(`${a.date} ${a.time_slot}`),
    );
});

async function enrichTreatments() {
  const entries = await Promise.all(
    completedAppointments.value.map(async (appt) => {
      try {
        const res = await fetch(
          `${apiBase}/api/treatment/view_treatment/${appt.id}`,
        );
        if (!res.ok) return [appt.id, null];
        return [appt.id, await res.json()];
      } catch {
        return [appt.id, null];
      }
    }),
  );

  treatmentByAppointment.value = Object.fromEntries(entries);
}

function doctorDisplay(doctorId) {
  const doc = doctors.value.find(
    (d) => Number(d.doctor_id) === Number(doctorId),
  );
  if (!doc) return `Doctor #${doctorId}`;
  return `${doc.name || "Unknown"}${doc.specialization ? ` (${doc.specialization})` : ""}`;
}

function treatmentFor(apptId) {
  return treatmentByAppointment.value[apptId] || null;
}

function hasTreatment(apptId) {
  return !!treatmentFor(apptId);
}

async function refreshPage() {
  loading.value = true;
  errorMessage.value = "";

  try {
    await Promise.all([fetchDoctors(), fetchAppointments()]);
    await enrichTreatments();
  } catch (err) {
    errorMessage.value = err?.message || "Failed to load treatment history";
  } finally {
    loading.value = false;
  }
}

onMounted(async () => {
  await resolvePatientId();
  await refreshPage();
});
</script>

<template>
  <section>
    <h1>My Treatments</h1>

    <p>
      This page focuses on diagnosis and doctor notes from completed
      appointments.
    </p>

    <p v-if="loading">Loading treatments...</p>
    <p v-if="errorMessage">{{ errorMessage }}</p>
    <p v-if="infoMessage">{{ infoMessage }}</p>

    <button @click="refreshPage" :disabled="loading">Refresh</button>

    <table v-if="!loading && completedAppointments.length">
      <thead>
        <tr>
          <th>Appointment</th>
          <th>Doctor</th>
          <th>Date</th>
          <th>Diagnosis</th>
          <th>Notes</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="appt in completedAppointments" :key="appt.id">
          <td>#{{ appt.id }}</td>
          <td>{{ doctorDisplay(appt.doctor_id) }}</td>
          <td>{{ appt.date }} {{ appt.time_slot }}</td>
          <td v-if="hasTreatment(appt.id)">
            {{ treatmentFor(appt.id).diagnosis || "Not entered" }}
          </td>
          <td v-else>Pending doctor update</td>
          <td v-if="hasTreatment(appt.id)">
            {{ treatmentFor(appt.id).notes || "No notes" }}
          </td>
          <td v-else>Pending doctor update</td>
        </tr>
      </tbody>
    </table>

    <p v-else-if="!loading">No completed appointments yet.</p>
  </section>
</template>

<style scoped></style>
