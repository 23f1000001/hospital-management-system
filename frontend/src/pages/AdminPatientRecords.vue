<script setup>
import { computed, onMounted, ref } from "vue";

const apiBase = "http://127.0.0.1:5000";

const loading = ref(false);
const errorMessage = ref("");

const patients = ref([]);
const patientSearch = ref("");
const selectedPatientId = ref("");
const selectedPatientDetails = ref(null);
const historyRows = ref([]);

function calculateAgeYears(dob) {
  if (!dob) return "-";
  const birthDate = new Date(dob);
  if (Number.isNaN(birthDate.getTime())) return "-";

  const today = new Date();
  let age = today.getFullYear() - birthDate.getFullYear();
  const monthDiff = today.getMonth() - birthDate.getMonth();
  const birthdayNotReached =
    monthDiff < 0 || (monthDiff === 0 && today.getDate() < birthDate.getDate());

  if (birthdayNotReached) age -= 1;
  return age < 0 ? "-" : age;
}

async function fetchAppointmentsForSelectedPatient() {
  if (!selectedPatientId.value) {
    historyRows.value = [];
    selectedPatientDetails.value = null;
    return;
  }

  const res = await fetch(`${apiBase}/api/admin/patient/${selectedPatientId.value}/history`);
  const data = await res.json();
  if (!res.ok)
    throw new Error(
      data.error || data.msg || "Failed to fetch patient history",
    );

  selectedPatientDetails.value = data.patient || null;
  historyRows.value = Array.isArray(data.history) ? data.history : [];
}

const sortedHistory = computed(() => {
  return [...historyRows.value].sort((a, b) =>
    `${b.date} ${b.time_slot}`.localeCompare(`${a.date} ${a.time_slot}`),
  );
});

async function fetchPatients() {
  loading.value = true;
  errorMessage.value = "";

  try {
    const q = patientSearch.value.trim();
    const path = q
      ? `${apiBase}/api/admin/patients/search?q=${encodeURIComponent(q)}`
      : `${apiBase}/api/admin/patients/search`;
    const res = await fetch(path);
    const data = await res.json();
    if (!res.ok) {
      errorMessage.value = data.error || data.msg || "Failed to fetch patients";
      return;
    }

    patients.value = Array.isArray(data) ? data : [];
    if (!patients.value.length) {
      selectedPatientId.value = "";
      selectedPatientDetails.value = null;
      historyRows.value = [];
      return;
    }

    const selectedExists = patients.value.some(
      (p) => String(p.patient_id) === selectedPatientId.value,
    );
    if (!selectedPatientId.value || !selectedExists) {
      selectedPatientId.value = String(patients.value[0].patient_id);
    }
    await fetchAppointmentsForSelectedPatient();
  } catch {
    errorMessage.value = "An error occurred while fetching patients";
  } finally {
    loading.value = false;
  }
}

async function refreshAll() {
  try {
    await fetchPatients();
  } catch (err) {
    errorMessage.value = err?.message || "Failed to load patient records";
  }
}

async function onPatientChange() {
  await fetchAppointmentsForSelectedPatient();
}

onMounted(async () => {
  await refreshAll();
});
</script>

<template>
  <section>
    <h1>Admin Patient Records</h1>
    <p>Search patient profiles and inspect full treatment/visit history.</p>

    <p v-if="loading">Loading...</p>
    <p v-if="errorMessage">{{ errorMessage }}</p>

    <div class="action-row">
      <input
        v-model="patientSearch"
        placeholder="Search by patient name/email/id"
      />
      <button class="btn btn-secondary btn-sm" @click="fetchPatients" :disabled="loading">
        Search
      </button>
    </div>

    <label>Patient:</label>
    <select v-model="selectedPatientId" @change="onPatientChange">
      <option value="" disabled>Select patient</option>
      <option
        v-for="p in patients"
        :key="p.patient_id"
        :value="String(p.patient_id)"
      >
        {{ p.username }} (Patient #{{ p.patient_id }})
      </option>
    </select>

    <button class="btn btn-secondary btn-sm" @click="refreshAll" :disabled="loading">Refresh</button>

    <div v-if="selectedPatientDetails" class="hms-page">
      <h3>Patient Details</h3>
      <p><strong>Name:</strong> {{ selectedPatientDetails.username || "-" }}</p>
      <p><strong>Email:</strong> {{ selectedPatientDetails.email || "-" }}</p>
      <p><strong>Gender:</strong> {{ selectedPatientDetails.gender || "-" }}</p>
      <p><strong>DOB:</strong> {{ selectedPatientDetails.dob || "-" }}</p>
      <p><strong>Age:</strong> {{ calculateAgeYears(selectedPatientDetails.dob) }}</p>
      <p><strong>Contact:</strong> {{ selectedPatientDetails.contact_number || "-" }}</p>
    </div>

    <table v-if="!loading && sortedHistory.length">
      <thead>
        <tr>
          <th>Appointment</th>
          <th>Doctor</th>
          <th>Department</th>
          <th>Date</th>
          <th>Slot</th>
          <th>Status</th>
          <th>Diagnosis</th>
          <th>Prescriptions</th>
          <th>Notes</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="appt in sortedHistory" :key="appt.appointment_id">
          <td>#{{ appt.appointment_id }}</td>
          <td>{{ appt.doctor_name || `#${appt.doctor_id}` }}</td>
          <td>{{ appt.doctor_specialization || "-" }}</td>
          <td>{{ appt.date }}</td>
          <td>{{ appt.time_slot }}</td>
          <td>{{ appt.status }}</td>
          <td>{{ appt.diagnosis || "-" }}</td>
          <td>{{ appt.prescriptions || "-" }}</td>
          <td>{{ appt.notes || "-" }}</td>
        </tr>
      </tbody>
    </table>

    <p v-else-if="!loading">No history rows for selected patient.</p>
  </section>
</template>

<style scoped></style>
