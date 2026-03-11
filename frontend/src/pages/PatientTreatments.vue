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
const detailModalOpen = ref(false);
const detailModalTitle = ref("");
const detailModalContent = ref("");

const exportMessage = ref("");
const exportError = ref("");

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

  if (user.patient_id) {
    patientId.value = Number(user.patient_id);
    return;
  }

  try {
    const res = await fetch(`${apiBase}/api/patient/by-user/${user.id}`);
    const data = await res.json();
    if (!res.ok) {
      errorMessage.value = data.error || data.msg || "Patient profile not found for current user";
      return;
    }
    patientId.value = Number(data.patient_id);
    const nextUser = { ...user, patient_id: patientId.value };
    localStorage.setItem("user", JSON.stringify(nextUser));
  } catch {
    errorMessage.value = "Failed to resolve patient profile";
  }
}

async function fetchDoctors() {
  try {
    const res = await fetch(`${apiBase}/api/patient/doctors/search`);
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

const treatmentCount = computed(
  () => completedAppointments.value.filter((appt) => hasTreatment(appt.id)).length,
);

const TEXT_PREVIEW_LIMIT = 48;

function shortText(value) {
  const text = String(value || "").trim();
  if (!text) return "-";
  if (text.length <= TEXT_PREVIEW_LIMIT) return text;
  return `${text.slice(0, TEXT_PREVIEW_LIMIT)}...`;
}

function needsViewMore(value) {
  const text = String(value || "").trim();
  return text.length > TEXT_PREVIEW_LIMIT;
}

function openDetailModal(title, content) {
  detailModalTitle.value = title;
  detailModalContent.value = String(content || "-");
  detailModalOpen.value = true;
}

function closeDetailModal() {
  detailModalOpen.value = false;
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

function exportTreatmentsCsv() {
  exportMessage.value = "";
  exportError.value = "";

  const rows = [
    [
      "appointment_id",
      "doctor_id",
      "doctor_name",
      "date",
      "time_slot",
      "status",
      "diagnosis",
      "prescriptions",
      "notes",
    ],
  ];

  for (const appt of completedAppointments.value) {
    const treatment = treatmentFor(appt.id);
    rows.push([
      String(appt.id ?? ""),
      String(appt.doctor_id ?? ""),
      doctorDisplay(appt.doctor_id),
      appt.date ? `'${String(appt.date)}` : "",
      String(appt.time_slot ?? ""),
      String(appt.status ?? ""),
      String(treatment?.diagnosis ?? ""),
      String(treatment?.prescriptions ?? ""),
      String(treatment?.notes ?? ""),
    ]);
  }

  if (rows.length <= 1) {
    exportError.value = "No completed appointments to export";
    return;
  }

  const csv = rows
    .map((line) => line.map((cell) => `"${String(cell).replaceAll('"', '""')}"`).join(","))
    .join("\n");

  const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `patient_treatments_${patientId.value || "na"}_${new Date().toISOString().slice(0, 10)}.csv`;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);

  exportMessage.value = "CSV downloaded successfully";
}

onMounted(async () => {
  await resolvePatientId();
  await refreshPage();
});

</script>

<template>
  <section class="hms-page">
    <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
      <div>
        <h1 class="h5 mb-1">My Treatments</h1>
        <p class="text-muted mb-0">Diagnosis and doctor notes from completed visits.</p>
      </div>
      <button class="btn btn-secondary btn-sm" @click="refreshPage" :disabled="loading">Refresh</button>
    </div>

    <div class="d-flex flex-wrap gap-2 mb-3">
      <span class="badge text-bg-secondary">Completed Visits: {{ completedAppointments.length }}</span>
      <span class="badge text-bg-success">Treatment Records: {{ treatmentCount }}</span>
      <span class="badge text-bg-warning">Pending Update: {{ completedAppointments.length - treatmentCount }}</span>
    </div>

    <p v-if="loading" class="text-muted">Loading treatments...</p>
    <p v-if="errorMessage" class="text-danger">{{ errorMessage }}</p>
    <p v-if="infoMessage" class="text-muted">{{ infoMessage }}</p>

    <div class="card mb-3">
      <div class="card-body">
      <h2 class="h6">Export</h2>
      <button class="btn btn-primary btn-sm" @click="exportTreatmentsCsv" :disabled="!patientId">
        Export Treatments CSV
      </button>
      <p v-if="exportMessage" class="text-success small mb-1">{{ exportMessage }}</p>
      <p v-if="exportError" class="text-danger small mb-0">{{ exportError }}</p>
      <p class="text-muted small mt-2 mb-0">CSV includes diagnosis, prescriptions, and notes.</p>
      </div>
    </div>

    <div class="card" v-if="!loading && completedAppointments.length">
      <div class="card-body">
      <div class="table-responsive">
    <table class="table table-sm">
      <thead>
        <tr>
          <th>Appointment</th>
          <th>Doctor</th>
          <th>Date</th>
          <th>Diagnosis</th>
          <th>Prescriptions</th>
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
            <span>{{ shortText(treatmentFor(appt.id).prescriptions || "No prescriptions") }}</span>
            <button
              v-if="needsViewMore(treatmentFor(appt.id).prescriptions)"
              type="button"
              class="btn btn-link btn-sm p-0 ms-1 align-baseline"
              @click="openDetailModal('Prescriptions', treatmentFor(appt.id).prescriptions)"
            >
              View more
            </button>
          </td>
          <td v-else>Pending doctor update</td>
          <td v-if="hasTreatment(appt.id)">
            <span>{{ shortText(treatmentFor(appt.id).notes || "No notes") }}</span>
            <button
              v-if="needsViewMore(treatmentFor(appt.id).notes)"
              type="button"
              class="btn btn-link btn-sm p-0 ms-1 align-baseline"
              @click="openDetailModal('Notes', treatmentFor(appt.id).notes)"
            >
              View more
            </button>
          </td>
          <td v-else>Pending doctor update</td>
        </tr>
      </tbody>
    </table>
      </div>
      </div>
    </div>

    <div v-if="detailModalOpen" class="text-modal-backdrop" @click.self="closeDetailModal">
      <div class="text-modal card">
        <div class="card-body">
          <div class="d-flex justify-content-between align-items-center mb-2">
            <h2 class="h6 mb-0">{{ detailModalTitle }}</h2>
            <button type="button" class="btn btn-secondary btn-sm" @click="closeDetailModal">Close</button>
          </div>
          <p class="mb-0 modal-content-text">{{ detailModalContent }}</p>
        </div>
      </div>
    </div>

    <p v-else-if="!loading" class="text-muted">No completed appointments yet.</p>
  </section>
</template>

<style scoped>
.text-modal-backdrop {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.4);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 1rem;
  z-index: 1050;
}

.text-modal {
  width: min(760px, 100%);
  max-height: 80vh;
  overflow: auto;
}

.modal-content-text {
  white-space: pre-wrap;
  word-break: break-word;
}
</style>
