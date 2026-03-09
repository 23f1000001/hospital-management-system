<script setup>
import { computed, onMounted, ref } from "vue";

const apiBase = "http://127.0.0.1:5000";

const loading = ref(false);
const errorMessage = ref("");
const successMessage = ref("");

const patientId = ref(null);
const appointments = ref([]);
const doctors = ref([]);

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
      successMessage.value = "Using user id fallback for patient mapping.";
      return;
    }

    patientId.value = data.patient_id;
  } catch {
    patientId.value = user.id;
    successMessage.value = "Using user id fallback for patient mapping.";
  }
}

async function fetchDoctors() {
  try {
    const res = await fetch(`${apiBase}/api/admin/doctorinfo`);
    const data = await res.json();
    if (!res.ok) {
      errorMessage.value =
        data.error || data.msg || "Failed to fetch doctor list";
      return;
    }
    doctors.value = Array.isArray(data) ? data : [];
  } catch {
    errorMessage.value = "An error occurred while fetching doctor list";
  }
}

async function fetchAppointments() {
  if (!patientId.value) return;

  loading.value = true;
  errorMessage.value = "";

  try {
    const res = await fetch(
      `${apiBase}/api/appointment/list/patient/${patientId.value}`,
    );
    const data = await res.json();
    if (!res.ok) {
      errorMessage.value =
        data.error || data.msg || "Failed to fetch appointments";
      return;
    }
    appointments.value = Array.isArray(data) ? data : [];
  } catch {
    errorMessage.value = "An error occurred while fetching appointments";
  } finally {
    loading.value = false;
  }
}

function doctorById(doctorId) {
  return (
    doctors.value.find((d) => Number(d.doctor_id) === Number(doctorId)) || null
  );
}

function doctorDisplay(doctorId) {
  const doc = doctorById(doctorId);
  if (!doc) return `Doctor #${doctorId}`;
  return `${doc.name || "Unknown"}${doc.specialization ? ` (${doc.specialization})` : ""}`;
}

function canCancel(appt) {
  return appt.status !== "completed" && appt.status !== "cancelled";
}

async function cancelAppointment(appt) {
  const confirmed = window.confirm(
    `Cancel appointment #${appt.id} on ${appt.date} at ${appt.time_slot}?`,
  );
  if (!confirmed) return;

  loading.value = true;
  errorMessage.value = "";
  successMessage.value = "";

  try {
    const res = await fetch(`${apiBase}/api/appointment/delete/${appt.id}`, {
      method: "DELETE",
    });
    const data = await res.json();
    if (!res.ok) {
      errorMessage.value =
        data.error || data.msg || "Failed to cancel appointment";
      return;
    }

    successMessage.value = `Appointment #${appt.id} cancelled successfully.`;
    await fetchAppointments();
  } catch {
    errorMessage.value = "An error occurred while cancelling appointment";
  } finally {
    loading.value = false;
  }
}

const sortedAppointments = computed(() => {
  return [...appointments.value].sort((a, b) => {
    if (a.date === b.date) return a.time_slot.localeCompare(b.time_slot);
    return a.date < b.date ? 1 : -1;
  });
});

async function refreshAll() {
  successMessage.value = "";
  await Promise.all([fetchDoctors(), fetchAppointments()]);
}

onMounted(async () => {
  await resolvePatientId();
  await refreshAll();
});
</script>

<template>
  <section>
    <h1>My Appointments</h1>

    <p v-if="loading">Loading appointments...</p>
    <p v-if="errorMessage">{{ errorMessage }}</p>
    <p v-if="successMessage">{{ successMessage }}</p>

    <button @click="refreshAll" :disabled="loading">Refresh</button>

    <table v-if="!loading && sortedAppointments.length">
      <thead>
        <tr>
          <th>ID</th>
          <th>Doctor</th>
          <th>Date</th>
          <th>Time Slot</th>
          <th>Status</th>
          <th>Action</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="appt in sortedAppointments" :key="appt.id">
          <td>{{ appt.id }}</td>
          <td>{{ doctorDisplay(appt.doctor_id) }}</td>
          <td>{{ appt.date }}</td>
          <td>{{ appt.time_slot }}</td>
          <td>{{ appt.status }}</td>
          <td>
            <button
              v-if="canCancel(appt)"
              @click="cancelAppointment(appt)"
              :disabled="loading"
            >
              Cancel
            </button>
            <span v-else>N/A</span>
          </td>
        </tr>
      </tbody>
    </table>

    <p v-else-if="!loading">No appointments found.</p>
  </section>
</template>

<style scoped></style>
