<script setup>
import { computed, onMounted, ref } from "vue";

const apiBase = "http://127.0.0.1:5000";
const doctorId = ref(null);
const appointments = ref([]); // raw backend appointment array for this doctor
const treatmentByAppointment = ref({}); // map: appointment_id -> treatment object or null
const loading = ref(false);
const errorMessage = ref("");

const showTreatmentModal = ref(false);
const selectedAppointmentId = ref(null);
const focusedAppointmentId = ref(null);
const treatmentForm = ref({
  diagnosis: "",
  prescriptions: "",
  notes: "",
});

function getLoggedInUser() {
  const raw = localStorage.getItem("user");
  if (!raw) return null;
  try {
    return JSON.parse(raw);
  } catch {
    return null;
  }
}

async function resolveDoctorId() {
  const user = getLoggedInUser();
  if (!user?.id) {
    errorMessage.value = "User session not found. Please login again.";
    return false;
  }

  if (user.doctor_id) {
    doctorId.value = Number(user.doctor_id);
    return true;
  }

  try {
    const res = await fetch(`${apiBase}/api/doctor/by-user/${user.id}`);
    const data = await res.json();
    if (!res.ok || !data?.doctor_id) {
      errorMessage.value = data?.error || data?.msg || "Doctor profile not found for current user";
      return false;
    }
    doctorId.value = Number(data.doctor_id);
    const nextUser = { ...user, doctor_id: doctorId.value };
    localStorage.setItem("user", JSON.stringify(nextUser));
    return true;
  } catch {
    errorMessage.value = "Failed to resolve doctor profile";
    return false;
  }
}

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

const completedCount = computed(
  () => pastAppointments.value.filter((appt) => appt.status === "completed").length,
);

const pendingTreatmentCount = computed(
  () =>
    pastAppointments.value.filter(
      (appt) => appt.status === "completed" && !hasTreatment(appt.id),
    ).length,
);

const focusedAppointment = computed(() => {
  if (!focusedAppointmentId.value) return null;
  return pastAppointments.value.find((appt) => appt.id === focusedAppointmentId.value) || null;
});

const focusedTreatment = computed(() => {
  if (!focusedAppointment.value) return null;
  return treatmentByAppointment.value[focusedAppointment.value.id] || null;
});

async function fetchDoctorAppointments() {
  if (!doctorId.value) return;
  loading.value = true;
  errorMessage.value = "";
  try {
    const res = await fetch(`${apiBase}/api/appointment/list/doctor/${doctorId.value}`);
    const data = await res.json();
    if (!res.ok) {
      errorMessage.value =
        data.error || data.msg || "Failed to fetch appointments";
      return;
    }
    appointments.value = data;
    if (!focusedAppointmentId.value && appointments.value.length) {
      focusedAppointmentId.value = appointments.value[0].id;
    }
    await fetchTreatmentFlagsForPastAppointments();
  } catch (err) {
    errorMessage.value = "An error occurred while fetching doctor treatments";
  } finally {
    loading.value = false;
  }
}

function focusAppointment(apptId) {
  focusedAppointmentId.value = apptId;
}

// For each past appointment, check if a treatment record already exists.
async function fetchTreatmentFlagsForPastAppointments() {
  const map = {};
  // for each past appt in list (pastAppointments)
  for (const appt of pastAppointments.value) {
    if (appt.status !== "completed") {
      map[appt.id] = null;
      continue;
    }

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
  resolveDoctorId().then((ok) => {
    if (ok) fetchDoctorAppointments();
  });
});
</script>

<template>
  <section class="hms-page">
    <div class="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-3">
      <div>
        <h1 class="h5 mb-1">Doctor Treatments</h1>
        <p class="text-muted mb-0">Past appointments and missing treatment updates.</p>
      </div>
      <button class="btn btn-secondary btn-sm" @click="fetchDoctorAppointments">Refresh</button>
    </div>

    <p v-if="loading" class="text-muted">Loading treatment history...</p>
    <p v-if="errorMessage" class="text-danger">{{ errorMessage }}</p>

    <div class="row g-3" v-else>
      <div class="col-12 col-lg-8">
        <div class="card">
          <div class="card-body">
            <h2 class="h6 mb-3">Past Appointments</h2>

            <div v-if="!pastAppointments.length" class="text-muted small">No past appointments found.</div>

            <div
              v-for="appt in pastAppointments"
              :key="appt.id"
              class="border rounded p-2 mb-2"
              :class="{ 'border-primary': focusedAppointmentId === appt.id }"
              role="button"
              @click="focusAppointment(appt.id)"
            >
              <div class="d-flex flex-wrap justify-content-between gap-2">
                <div>
                  <div class="fw-semibold">Appointment #{{ appt.id }}</div>
                  <div class="small text-muted">
                    {{ appt.patient_name || `Patient #${appt.patient_id}` }} · {{ appt.patient_email || "No email" }}
                  </div>
                  <div class="small text-muted">{{ appt.date }} {{ appt.time_slot }}</div>
                </div>
                <div class="d-flex align-items-center gap-2">
                  <span class="badge" :class="appt.status === 'completed' ? 'text-bg-success' : 'text-bg-secondary'">
                    {{ appt.status }}
                  </span>
                  <button class="btn btn-outline-success btn-sm" v-if="appt.status !== 'completed'" @click.stop="markComplete(appt.id)">
                    Mark Completed
                  </button>
                  <span v-else-if="hasTreatment(appt.id)" class="badge text-bg-info">Treatment exists</span>
                  <button class="btn btn-outline-primary btn-sm" v-else @click.stop="openTreatmentModal(appt)">
                    Add Missing Treatment
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <div class="col-12 col-lg-4">
        <div class="card mb-3">
          <div class="card-body">
            <h2 class="h6 mb-2">Summary</h2>
            <div class="d-flex flex-wrap gap-2">
              <span class="badge text-bg-secondary">Past: {{ pastAppointments.length }}</span>
              <span class="badge text-bg-success">Completed: {{ completedCount }}</span>
              <span class="badge text-bg-warning">Needs Treatment: {{ pendingTreatmentCount }}</span>
            </div>
          </div>
        </div>

        <div class="card">
          <div class="card-body">
            <h2 class="h6 mb-2">Selected Appointment</h2>
            <div v-if="focusedAppointment" class="small">
              <p class="mb-1"><strong>ID:</strong> #{{ focusedAppointment.id }}</p>
              <p class="mb-1"><strong>Patient:</strong> {{ focusedAppointment.patient_name || focusedAppointment.patient_id }}</p>
              <p class="mb-1"><strong>Email:</strong> {{ focusedAppointment.patient_email || '-' }}</p>
              <p class="mb-1"><strong>Date/Slot:</strong> {{ focusedAppointment.date }} {{ focusedAppointment.time_slot }}</p>
              <p class="mb-0"><strong>Treatment:</strong> {{ hasTreatment(focusedAppointment.id) ? 'Available' : 'Missing' }}</p>
              <hr class="my-2" />
              <p class="mb-1"><strong>Diagnosis:</strong> {{ focusedTreatment?.diagnosis || '-' }}</p>
              <p class="mb-1"><strong>Prescriptions:</strong> {{ focusedTreatment?.prescriptions || '-' }}</p>
              <p class="mb-0"><strong>Notes:</strong> {{ focusedTreatment?.notes || '-' }}</p>
            </div>
            <p v-else class="text-muted small mb-0">Select an appointment to inspect details.</p>
          </div>
        </div>
      </div>
    </div>

    <div v-if="showTreatmentModal" class="card mt-3">
      <div class="card-body">
        <h2 class="h6">Add Treatment</h2>
        <form @submit.prevent="markDoneAndSaveTreatment" class="row g-2">
          <div class="col-12">
            <input v-model="treatmentForm.diagnosis" class="form-control" placeholder="Diagnosis" required />
          </div>
          <div class="col-12">
            <input v-model="treatmentForm.prescriptions" class="form-control" placeholder="Prescriptions" required />
          </div>
          <div class="col-12">
            <input v-model="treatmentForm.notes" class="form-control" placeholder="Notes" required />
          </div>
          <div class="col-12 d-flex gap-2">
            <button type="submit" class="btn btn-primary btn-sm">Save Treatment</button>
            <button type="button" class="btn btn-secondary btn-sm" @click="showTreatmentModal = false">Cancel</button>
          </div>
        </form>
      </div>
    </div>
  </section>
</template>

<style scoped></style>
