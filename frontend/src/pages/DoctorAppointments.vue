<script setup>
import { ref, onMounted, computed } from "vue";
import { useRouter } from "vue-router";

const router = useRouter();
const DoctorId = 1; // temporary doctor profile id for local testing
const appointments = ref([]); // raw backend appointment array for this doctor
const loading = ref(false);
const errorMessage = ref("");
const showTreatmentModal = ref(false); //by default off until u toggle to add treatment
const selectedAppointmentId = ref(null); // store the appointment id we are adding treatment for, so we can link treatment to correct appointment when saving
const treatmentForm = ref({
  diagnosis: "",
  prescriptions: "",
  notes: "",
}); // used in modal form for adding treatment details

// Convert current browser date to YYYY-MM-DD so it matches backend date strings.
function todayString() {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, "0");
  const d = String(now.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

// Today appointments only (ignore time), sorted by slot for easier doctor view.
const todayAppointments = computed(() => {
  const today = todayString();
  return appointments.value
    .filter((appt) => appt.date === today)
    .sort((a, b) => a.time_slot.localeCompare(b.time_slot));
});

// Upcoming means future dates after today.
const upcomingAppointments = computed(() => {
  const today = todayString();
  return appointments.value
    .filter((appt) => appt.date > today)
    .sort((a, b) =>
      `${a.date} ${a.time_slot}`.localeCompare(`${b.date} ${b.time_slot}`),
    );
});

// Past means strictly before today.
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
  } catch (err) {
    errorMessage.value = "An error occurred while fetching appointments";
  } finally {
    loading.value = false;
  }
}
// when doctor click add, we open modal and pass appointment id as appt.id set to selectedAppointmentId
// so we write form, treatmentForm has details, then it is passed to
//markDoneAndSaveTreatment function, and its just appended.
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
// when doctor click add, we open modal and pass appointment
async function markDoneAndSaveTreatment() {
  if (!selectedAppointmentId.value) return;

  try {
    // Step 1: mark appointment as completed so treatment API accepts it.
    const statusRes = await fetch(
      `http://127.0.0.1:5000/api/appointment/${selectedAppointmentId.value}/update_status`,
      {
        method: "PATCH",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ status: "completed" }),
      },
    );
    const statusData = await statusRes.json();
    if (!statusRes.ok) {
      errorMessage.value =
        statusData.error || statusData.msg || "Failed to mark appointment done";
      return;
    }

    // Step 2: create treatment record for this appointment.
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

function goToTreatments() {
  router.push("/doctor/treatments");
}

onMounted(() => {
  fetchDoctorAppointments();
});
</script>

<template>
  <div>
    <h1>Doctor Appointments View</h1>
    <p>
      This page shows upcoming appointments and today's working list. Doctor can
      mark done and add treatment notes for today's visits.
    </p>
    <p v-if="loading">Loading appointments...</p>

    <p v-if="errorMessage">{{ errorMessage }}</p>

    <h2>Upcoming Appointments</h2>
    <p v-if="!loading && !upcomingAppointments.length">
      No upcoming appointments.
    </p>
    <ul v-else-if="!loading">
      <li v-for="appt in upcomingAppointments" :key="`upcoming-${appt.id}`">
        Appointment #{{ appt.id }} with Patient {{ appt.patient_id }} on
        {{ appt.date }} at {{ appt.time_slot }} - Status: {{ appt.status }}
      </li>
    </ul>

    <h2>Today's Appointments</h2>
    <p v-if="!loading && !todayAppointments.length">
      No appointments for today.
    </p>
    <ul v-else-if="!loading">
      <li v-for="appt in todayAppointments" :key="appt.id">
        Appointment #{{ appt.id }} with Patient {{ appt.patient_id }} on
        {{ appt.date }} at {{ appt.time_slot }} - Status: {{ appt.status }}
        <button
          v-if="appt.status !== 'completed'"
          @click="openTreatmentModal(appt)"
        >
          Mark Done + Add Treatment
        </button>
      </li>
    </ul>

    <h2>Past Appointments</h2>
    <p v-if="!loading && !pastAppointments.length">No past appointments.</p>
    <ul v-else-if="!loading">
      <li v-for="appt in pastAppointments" :key="`past-${appt.id}`">
        Appointment #{{ appt.id }} with Patient {{ appt.patient_id }} on
        {{ appt.date }} at {{ appt.time_slot }} - Status: {{ appt.status }}
      </li>
    </ul>
    <button @click="goToTreatments">Go to Treatments</button>

    <button @click="fetchDoctorAppointments">Refresh</button>

    <div v-if="showTreatmentModal">
      <h2>Treatment Entry</h2>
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
