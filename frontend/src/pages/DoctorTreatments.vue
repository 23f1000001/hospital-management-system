<script setup>
import { computed, onMounted, ref } from "vue";

const DoctorId = 1; // temporary doctor profile id for local testing
const appointments = ref([]); // raw backend appointment array for this doctor
const treatmentByAppointment = ref({}); // map: appointment_id -> treatment object or null
const loading = ref(false);
const errorMessage = ref("");

const showTreatmentModal = ref(false);
const selectedAppointmentId = ref(null);
const treatmentForm = ref({
  diagnosis: "",
  prescriptions: "",
  notes: "",
});

// Convert current browser date to YYYY-MM-DD for simple string comparison.
function todayString() {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, "0");
  const d = String(now.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

// Past means strictly before today (yesterday and older).
// after this runs, it's final returning is a list  of past appointments like an array
const pastAppointments = computed(() => {
  const today = todayString();
  return appointments.value
    .filter((appt) => appt.date < today)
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
        data.error || data.msg || "Failed to fetch appointments";
      return;
    }
    appointments.value = data;
    await fetchTreatmentFlagsForPastAppointments();
  } catch (err) {
    errorMessage.value = "An error occurred while fetching doctor treatments";
  } finally {
    loading.value = false;
  }
}

// For each past appointment, check if a treatment record already exists.
async function fetchTreatmentFlagsForPastAppointments() {
  const map = {};
  // for each past appt in list (pastAppointments)
  for (const appt of pastAppointments.value) {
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
  //after looping all past appts according to treatment logic,
  // we set treatmentByAppointment map to the map we just built.
  treatmentByAppointment.value = map;
}

function hasTreatment(apptId) {
  return !!treatmentByAppointment.value[apptId];
}

function openTreatmentModal(appt) {
  selectedAppointmentId.value = appt.id;
  errorMessage.value = "";
  treatmentForm.value = {
    diagnosis: "",
    prescriptions: "",
    notes: "",
  };
  showTreatmentModal.value = true;
}

async function markDoneAndSaveTreatment() {
  if (!selectedAppointmentId.value) return;

  try {
    const trRes = await fetch(
      `http://127.0.0.1:5000/api/treatment/create/${selectedAppointmentId.value}`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(treatmentForm.value),
      },
    );
    const trData = await trRes.json();
    if (!trRes.ok) {
      errorMessage.value =
        trData.error || trData.msg || "Failed to save treatment";
      return;
    }

    showTreatmentModal.value = false;
    await fetchDoctorAppointments();
  } catch (err) {
    errorMessage.value = "An error occurred while saving treatment";
  }
}
async function markComplete(apptId) {
  try {
    const res = await fetch(
      `http://127.0.0.1:5000/api/appointment/${apptId}/update_status`,
      {
        method: "PATCH",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ status: "completed" }),
      },
    );
    const data = await res.json();
    if (!res.ok) {
      errorMessage.value =
        data.error || data.msg || "Failed to mark appointment completed";
      return;
    }
    await fetchDoctorAppointments();
  } catch (err) {
    errorMessage.value =
      "An error occurred while marking appointment completed";
  }
}

onMounted(() => {
  fetchDoctorAppointments();
});
</script>

<template>
  <div>
    <h1>Doctor Treatments</h1>
    <p>
      This page shows past appointments. Doctor can add treatment for old
      appointments that are still missing treatment.
    </p>

    <p v-if="loading">Loading treatment history...</p>
    <p v-else-if="errorMessage">{{ errorMessage }}</p>
    <p v-else-if="!pastAppointments.length">No past appointments found.</p>

    <ul v-else>
      <li v-for="appt in pastAppointments" :key="appt.id">
        Appointment #{{ appt.id }} with Patient {{ appt.patient_id }} on
        {{ appt.date }} at {{ appt.time_slot }} - Status: {{ appt.status }}
        <button
          v-if="appt.status !== 'completed'"
          @click="markComplete(appt.id)"
        >
          Mark Completed
        </button>
        <span v-else-if="hasTreatment(appt.id)">Treatment exists</span>
        <button v-else @click="openTreatmentModal(appt)">
          Add Missing Treatment
        </button>
      </li>
    </ul>

    <button @click="fetchDoctorAppointments">Refresh</button>

    <div v-if="showTreatmentModal">
      <h2>Add Treatment</h2>
      <form @submit.prevent="markDoneAndSaveTreatment">
        <input
          v-model="treatmentForm.diagnosis"
          placeholder="Diagnosis"
          required
        />
        <input
          v-model="treatmentForm.prescriptions"
          placeholder="Prescriptions"
          required
        />
        <input v-model="treatmentForm.notes" placeholder="Notes" required />
        <button type="submit">Save Treatment</button>
        <button type="button" @click="showTreatmentModal = false">
          Cancel
        </button>
      </form>
    </div>
  </div>
</template>

<style scoped></style>
