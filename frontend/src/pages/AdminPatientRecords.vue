<script setup>
import { computed, onMounted, ref } from "vue";

const apiBase = "http://127.0.0.1:5000";

const loading = ref(false);
const errorMessage = ref("");
const successMessage = ref("");

const users = ref([]);
const patients = ref([]);
const selectedPatientId = ref("");
const appointments = ref([]);
const treatmentByAppointment = ref({});

const showPrescriptionModal = ref(false);
const selectedAppointmentId = ref(null);
const prescriptionForm = ref({ prescriptions: "", notes: "" });

async function fetchUsers() {
  const res = await fetch(`${apiBase}/api/admin/userinfo`);
  const data = await res.json();
  if (!res.ok)
    throw new Error(data.error || data.msg || "Failed to fetch users");
  users.value = Array.isArray(data) ? data : [];
}

async function buildPatientListFromUsers() {
  const rows = await Promise.all(
    users.value.map(async (u) => {
      try {
        const res = await fetch(`${apiBase}/api/patient/by-user/${u.user_id}`);
        if (!res.ok) return null;
        const data = await res.json();
        return {
          patient_id: data.patient_id,
          user_id: u.user_id,
          username: u.username,
          email: u.email,
        };
      } catch {
        return null;
      }
    }),
  );

  patients.value = rows.filter(Boolean);
  if (!selectedPatientId.value && patients.value.length) {
    selectedPatientId.value = String(patients.value[0].patient_id);
  }
}

async function fetchAppointmentsForSelectedPatient() {
  if (!selectedPatientId.value) {
    appointments.value = [];
    treatmentByAppointment.value = {};
    return;
  }

  const res = await fetch(
    `${apiBase}/api/appointment/list/patient/${selectedPatientId.value}`,
  );
  const data = await res.json();
  if (!res.ok)
    throw new Error(
      data.error || data.msg || "Failed to fetch patient appointments",
    );

  appointments.value = Array.isArray(data) ? data : [];
  await enrichTreatments();
}

async function enrichTreatments() {
  const entries = await Promise.all(
    appointments.value.map(async (appt) => {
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

const sortedAppointments = computed(() => {
  return [...appointments.value].sort((a, b) =>
    `${b.date} ${b.time_slot}`.localeCompare(`${a.date} ${a.time_slot}`),
  );
});

function hasTreatment(appointmentId) {
  return !!treatmentByAppointment.value[appointmentId];
}

function treatmentFor(appointmentId) {
  return treatmentByAppointment.value[appointmentId] || null;
}

async function updateAppointmentStatus(appt, status) {
  loading.value = true;
  errorMessage.value = "";
  successMessage.value = "";

  try {
    const res = await fetch(
      `${apiBase}/api/appointment/${appt.id}/update_status`,
      {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status }),
      },
    );
    const data = await res.json();
    if (!res.ok) {
      errorMessage.value = data.error || data.msg || "Failed to update status";
      return;
    }

    successMessage.value = `Appointment #${appt.id} updated to ${status}.`;
    await fetchAppointmentsForSelectedPatient();
  } catch {
    errorMessage.value = "An error occurred while updating appointment status";
  } finally {
    loading.value = false;
  }
}

function openPrescriptionModal(appt) {
  selectedAppointmentId.value = appt.id;
  const existing = treatmentFor(appt.id);
  prescriptionForm.value = {
    prescriptions: existing?.prescriptions || "",
    notes: existing?.notes || "",
  };
  showPrescriptionModal.value = true;
}

async function savePrescription() {
  if (!selectedAppointmentId.value) return;

  loading.value = true;
  errorMessage.value = "";
  successMessage.value = "";

  try {
    const res = await fetch(
      `${apiBase}/api/treatment/prescription/${selectedAppointmentId.value}`,
      {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(prescriptionForm.value),
      },
    );
    const data = await res.json();
    if (!res.ok) {
      errorMessage.value =
        data.error || data.msg || "Failed to save prescription";
      return;
    }

    successMessage.value = data.msg || "Prescription saved";
    showPrescriptionModal.value = false;
    await fetchAppointmentsForSelectedPatient();
  } catch {
    errorMessage.value = "An error occurred while saving prescription";
  } finally {
    loading.value = false;
  }
}

async function refreshAll() {
  loading.value = true;
  errorMessage.value = "";
  successMessage.value = "";

  try {
    await fetchUsers();
    await buildPatientListFromUsers();
    await fetchAppointmentsForSelectedPatient();
  } catch (err) {
    errorMessage.value = err?.message || "Failed to load patient records";
  } finally {
    loading.value = false;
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
    <p>
      Inspect patient appointments and edit appointment status or prescriptions.
    </p>

    <p v-if="loading">Loading...</p>
    <p v-if="errorMessage">{{ errorMessage }}</p>
    <p v-if="successMessage">{{ successMessage }}</p>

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

    <button @click="refreshAll" :disabled="loading">Refresh</button>

    <table v-if="!loading && sortedAppointments.length">
      <thead>
        <tr>
          <th>ID</th>
          <th>Doctor</th>
          <th>Date</th>
          <th>Slot</th>
          <th>Status</th>
          <th>Status Actions</th>
          <th>Prescription</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="appt in sortedAppointments" :key="appt.id">
          <td>#{{ appt.id }}</td>
          <td>{{ appt.doctor_id }}</td>
          <td>{{ appt.date }}</td>
          <td>{{ appt.time_slot }}</td>
          <td>{{ appt.status }}</td>
          <td>
            <button
              @click="updateAppointmentStatus(appt, 'booked')"
              :disabled="loading"
            >
              Set Booked
            </button>
            <button
              @click="updateAppointmentStatus(appt, 'completed')"
              :disabled="loading"
            >
              Set Completed
            </button>
            <button
              @click="updateAppointmentStatus(appt, 'cancelled')"
              :disabled="loading"
            >
              Set Cancelled
            </button>
          </td>
          <td>
            <button
              @click="openPrescriptionModal(appt)"
              :disabled="appt.status !== 'completed'"
            >
              {{
                hasTreatment(appt.id) ? "Edit Prescription" : "Add Prescription"
              }}
            </button>
          </td>
        </tr>
      </tbody>
    </table>

    <p v-else-if="!loading">No appointments for selected patient.</p>

    <div v-if="showPrescriptionModal">
      <h2>Prescription Editor</h2>
      <form @submit.prevent="savePrescription">
        <input
          v-model="prescriptionForm.prescriptions"
          placeholder="Prescriptions"
          required
        />
        <input
          v-model="prescriptionForm.notes"
          placeholder="Notes (optional)"
        />
        <button type="submit">Save</button>
        <button type="button" @click="showPrescriptionModal = false">
          Cancel
        </button>
      </form>
    </div>
  </section>
</template>

<style scoped></style>
