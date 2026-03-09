<script setup>
import { computed, onMounted, ref } from "vue";

const apiBase = "http://127.0.0.1:5000";

const loading = ref(false);
const errorMessage = ref("");
const successMessage = ref("");

const doctors = ref([]);
const selectedDoctorId = ref("");
const appointments = ref([]);
const treatmentByAppointment = ref({});

const showPrescriptionModal = ref(false);
const selectedAppointmentId = ref(null);
const prescriptionForm = ref({ prescriptions: "", notes: "" });

async function fetchDoctors() {
  const res = await fetch(`${apiBase}/api/admin/doctorinfo`);
  const data = await res.json();
  if (!res.ok)
    throw new Error(data.error || data.msg || "Failed to fetch doctors");
  doctors.value = Array.isArray(data) ? data : [];
  if (!selectedDoctorId.value && doctors.value.length) {
    selectedDoctorId.value = String(doctors.value[0].doctor_id);
  }
}

async function fetchAppointmentsForSelectedDoctor() {
  if (!selectedDoctorId.value) {
    appointments.value = [];
    treatmentByAppointment.value = {};
    return;
  }

  const res = await fetch(
    `${apiBase}/api/appointment/list/doctor/${selectedDoctorId.value}`,
  );
  const data = await res.json();
  if (!res.ok)
    throw new Error(
      data.error || data.msg || "Failed to fetch doctor appointments",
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
    await fetchAppointmentsForSelectedDoctor();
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
    await fetchAppointmentsForSelectedDoctor();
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
    await fetchDoctors();
    await fetchAppointmentsForSelectedDoctor();
  } catch (err) {
    errorMessage.value = err?.message || "Failed to load doctor records";
  } finally {
    loading.value = false;
  }
}

async function onDoctorChange() {
  await fetchAppointmentsForSelectedDoctor();
}

onMounted(async () => {
  await refreshAll();
});
</script>

<template>
  <section>
    <h1>Admin Doctor Records</h1>
    <p>
      Inspect doctor appointments and edit appointment status or prescriptions.
    </p>

    <p v-if="loading">Loading...</p>
    <p v-if="errorMessage">{{ errorMessage }}</p>
    <p v-if="successMessage">{{ successMessage }}</p>

    <label>Doctor:</label>
    <select v-model="selectedDoctorId" @change="onDoctorChange">
      <option value="" disabled>Select doctor</option>
      <option
        v-for="doc in doctors"
        :key="doc.doctor_id"
        :value="String(doc.doctor_id)"
      >
        {{ doc.name }} ({{ doc.specialization || "General" }})
      </option>
    </select>

    <button @click="refreshAll" :disabled="loading">Refresh</button>

    <table v-if="!loading && sortedAppointments.length">
      <thead>
        <tr>
          <th>ID</th>
          <th>Patient</th>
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
          <td>{{ appt.patient_id }}</td>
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

    <p v-else-if="!loading">No appointments for selected doctor.</p>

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
