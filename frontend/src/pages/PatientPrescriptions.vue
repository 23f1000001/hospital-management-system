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
    // Non-critical for prescriptions page.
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

function treatmentFor(apptId) {
  return treatmentByAppointment.value[apptId] || null;
}

function doctorDisplay(doctorId) {
  const doc = doctors.value.find(
    (d) => Number(d.doctor_id) === Number(doctorId),
  );
  if (!doc) return `Doctor #${doctorId}`;
  return `${doc.name || "Unknown"}${doc.specialization ? ` (${doc.specialization})` : ""}`;
}

const prescriptionRows = computed(() => {
  return completedAppointments.value
    .map((appt) => ({
      appointment: appt,
      treatment: treatmentFor(appt.id),
    }))
    .filter((row) => !!row.treatment && !!row.treatment.prescriptions);
});

async function refreshPage() {
  loading.value = true;
  errorMessage.value = "";

  try {
    await Promise.all([fetchDoctors(), fetchAppointments()]);
    await enrichTreatments();
  } catch (err) {
    errorMessage.value = err?.message || "Failed to load prescriptions";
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
    <h1>My Prescriptions</h1>

    <p>This page focuses on medication instructions from treatment records.</p>

    <p v-if="loading">Loading prescriptions...</p>
    <p v-if="errorMessage">{{ errorMessage }}</p>
    <p v-if="infoMessage">{{ infoMessage }}</p>

    <button @click="refreshPage" :disabled="loading">Refresh</button>

    <table v-if="!loading && prescriptionRows.length">
      <thead>
        <tr>
          <th>Appointment</th>
          <th>Doctor</th>
          <th>Date</th>
          <th>Prescriptions</th>
          <th>Related Notes</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="row in prescriptionRows" :key="row.appointment.id">
          <td>#{{ row.appointment.id }}</td>
          <td>{{ doctorDisplay(row.appointment.doctor_id) }}</td>
          <td>{{ row.appointment.date }} {{ row.appointment.time_slot }}</td>
          <td>{{ row.treatment.prescriptions }}</td>
          <td>{{ row.treatment.notes || "No notes" }}</td>
        </tr>
      </tbody>
    </table>

    <p v-else-if="!loading">No prescriptions available yet.</p>
  </section>
</template>

<style scoped></style>
