<script setup>
import { computed, onMounted, ref } from "vue";

const DoctorId = 1; // temporary doctor profile id for local testing
const appointments = ref([]); // raw backend appointments for this doctor
const treatmentByAppointment = ref({}); // map: appointment_id -> treatment object or null
const loading = ref(false);
const errorMessage = ref("");

const showPrescriptionModal = ref(false);
const selectedAppointmentId = ref(null);
const prescriptionForm = ref({
  prescriptions: "",
  notes: "",
});

// Show only completed appointments for prescription add/update workflow.
const completedAppointments = computed(() => {
  return appointments.value
    .filter((appt) => appt.status === "completed")
    .sort((a, b) =>
      `${b.date} ${b.time_slot}`.localeCompare(`${a.date} ${a.time_slot}`),
    );
});

async function fetchDoctorAppointments() {
  loading.value = true;
  errorMessage.value = "";
  try {
    const res = await fetch(
      `http://127.0.0.1:5000/api/appointment/list/doctor/${DoctorId}`,
    );
    const data = await res.json();
    if (!res.ok) {
      errorMessage.value =
        data.error || data.msg || "Failed to fetch completed appointments";
      return;
    }

    appointments.value = data;
    await fetchTreatmentFlagsForCompletedAppointments();
  } catch (err) {
    errorMessage.value = "An error occurred while fetching prescriptions view";
  } finally {
    loading.value = false;
  }
}

// For each completed appointment, fetch existing treatment if present.
async function fetchTreatmentFlagsForCompletedAppointments() {
  const map = {};
  for (const appt of completedAppointments.value) {
    try {
      const res = await fetch(
        `http://127.0.0.1:5000/api/treatment/view_treatment/${appt.id}`,
      );
      if (res.ok) {
        map[appt.id] = await res.json();
      } else if (res.status === 404) {
        map[appt.id] = null;
      } else {
        map[appt.id] = null;
      }
    } catch {
      map[appt.id] = null;
    }
  }

  treatmentByAppointment.value = map;
}

function hasTreatment(apptId) {
  return !!treatmentByAppointment.value[apptId];
}

function openPrescriptionModal(appt) {
  selectedAppointmentId.value = appt.id;
  errorMessage.value = "";

  const existing = treatmentByAppointment.value[appt.id];
  prescriptionForm.value = {
    prescriptions: existing?.prescriptions || "",
    notes: existing?.notes || "",
  };

  showPrescriptionModal.value = true;
}

async function savePrescription() {
  if (!selectedAppointmentId.value) return;

  try {
    const res = await fetch(
      `http://127.0.0.1:5000/api/treatment/prescription/${selectedAppointmentId.value}`,
      {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(prescriptionForm.value),
      },
    );

    const data = await res.json();
    if (!res.ok) {
      errorMessage.value =
        data.error || data.msg || "Failed to save prescription";
      return;
    }

    showPrescriptionModal.value = false;
    await fetchDoctorAppointments();
  } catch (err) {
    errorMessage.value = "An error occurred while saving prescription";
  }
}

onMounted(() => {
  fetchDoctorAppointments();
});
</script>

<template>
  <div>
    <h1>Doctor Prescriptions View</h1>
    <p>
      This page shows completed appointments where doctor can add or update
      prescriptions.
    </p>

    <p v-if="loading">Loading completed appointments...</p>
    <p v-else-if="errorMessage">{{ errorMessage }}</p>
    <p v-else-if="!completedAppointments.length">
      No completed appointments found.
    </p>

    <ul v-else>
      <li v-for="appt in completedAppointments" :key="appt.id">
        Appointment #{{ appt.id }} with Patient {{ appt.patient_id }} on
        {{ appt.date }} at {{ appt.time_slot }} - Status: {{ appt.status }}

        <button @click="openPrescriptionModal(appt)">
          {{
            hasTreatment(appt.id) ? "Update Prescription" : "Add Prescription"
          }}
        </button>
      </li>
    </ul>

    <button @click="fetchDoctorAppointments">Refresh</button>

    <div v-if="showPrescriptionModal">
      <h2>Prescription Form</h2>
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
        <button type="submit">Save Prescription</button>
        <button type="button" @click="showPrescriptionModal = false">
          Cancel
        </button>
      </form>
    </div>
  </div>
</template>

<style scoped></style>
