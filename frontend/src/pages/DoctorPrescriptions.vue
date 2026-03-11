<script setup>
import { computed, onMounted, ref } from "vue";

const apiBase = "http://127.0.0.1:5000";
const doctorId = ref(null);
const appointments = ref([]);
const treatmentByAppointment = ref({});
const loading = ref(false);
const errorMessage = ref("");

const showPrescriptionModal = ref(false);
const selectedAppointmentId = ref(null);
const focusedAppointmentId = ref(null);
const prescriptionForm = ref({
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
      errorMessage.value =
        data?.error || data?.msg || "Doctor profile not found for current user";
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

const completedAppointments = computed(() => {
  return appointments.value
    .filter((appt) => appt.status === "completed")
    .sort((a, b) =>
      `${b.date} ${b.time_slot}`.localeCompare(`${a.date} ${a.time_slot}`),
    );
});

const existingPrescriptionCount = computed(
  () => completedAppointments.value.filter((appt) => hasTreatment(appt.id)).length,
);

const focusedAppointment = computed(() => {
  if (!focusedAppointmentId.value) return null;
  return (
    completedAppointments.value.find(
      (appt) => appt.id === focusedAppointmentId.value,
    ) || null
  );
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
        data.error || data.msg || "Failed to fetch completed appointments";
      return;
    }

    appointments.value = data;
    if (!focusedAppointmentId.value && data.length) {
      focusedAppointmentId.value = data[0].id;
    }
    await fetchTreatmentFlagsForCompletedAppointments();
  } catch {
    errorMessage.value = "An error occurred while fetching prescriptions view";
  } finally {
    loading.value = false;
  }
}

async function fetchTreatmentFlagsForCompletedAppointments() {
  const map = {};
  for (const appt of completedAppointments.value) {
    try {
      const res = await fetch(
        `http://127.0.0.1:5000/api/treatment/view_treatment/${appt.id}`,
      );
      if (res.ok) {
        map[appt.id] = await res.json();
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

function focusAppointment(apptId) {
  focusedAppointmentId.value = apptId;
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
      errorMessage.value = data.error || data.msg || "Failed to save prescription";
      return;
    }

    showPrescriptionModal.value = false;
    await fetchDoctorAppointments();
  } catch {
    errorMessage.value = "An error occurred while saving prescription";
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
        <h1 class="h5 mb-1">Update Prescriptions</h1>
        <p class="text-muted mb-0">Add or update medication notes for completed visits.</p>
      </div>
      <button class="btn btn-secondary btn-sm" @click="fetchDoctorAppointments">Refresh</button>
    </div>

    <p v-if="loading" class="text-muted">Loading completed appointments...</p>
    <p v-else-if="errorMessage" class="text-danger">{{ errorMessage }}</p>

    <div class="row g-3" v-else>
      <div class="col-12 col-lg-8">
        <div class="card">
          <div class="card-body">
            <h2 class="h6 mb-3">Completed Appointments</h2>
            <p v-if="!completedAppointments.length" class="text-muted small mb-0">No completed appointments found.</p>

            <div
              v-for="appt in completedAppointments"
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
                <button class="btn btn-outline-primary btn-sm" @click.stop="openPrescriptionModal(appt)">
                  {{ hasTreatment(appt.id) ? "Update Prescription" : "Add Prescription" }}
                </button>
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
              <span class="badge text-bg-secondary">Completed: {{ completedAppointments.length }}</span>
              <span class="badge text-bg-success">With Prescription: {{ existingPrescriptionCount }}</span>
              <span class="badge text-bg-warning">Need Update: {{ completedAppointments.length - existingPrescriptionCount }}</span>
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
              <p class="mb-0"><strong>Prescription:</strong> {{ hasTreatment(focusedAppointment.id) ? 'Present' : 'Not added' }}</p>
              <hr class="my-2" />
              <p class="mb-1"><strong>Diagnosis:</strong> {{ focusedTreatment?.diagnosis || '-' }}</p>
              <p class="mb-1"><strong>Current Prescriptions:</strong> {{ focusedTreatment?.prescriptions || '-' }}</p>
              <p class="mb-0"><strong>Notes:</strong> {{ focusedTreatment?.notes || '-' }}</p>
            </div>
            <p v-else class="text-muted small mb-0">Select an appointment to inspect details.</p>
          </div>
        </div>
      </div>
    </div>

    <div v-if="showPrescriptionModal" class="card mt-3">
      <div class="card-body">
        <h2 class="h6">Prescription Form</h2>
        <form @submit.prevent="savePrescription" class="row g-2">
          <div class="col-12">
            <input v-model="prescriptionForm.prescriptions" class="form-control" placeholder="Prescriptions" required />
          </div>
          <div class="col-12">
            <input v-model="prescriptionForm.notes" class="form-control" placeholder="Notes (optional)" />
          </div>
          <div class="col-12 d-flex gap-2">
            <button type="submit" class="btn btn-primary btn-sm">Save Prescription</button>
            <button type="button" class="btn btn-secondary btn-sm" @click="showPrescriptionModal = false">Cancel</button>
          </div>
        </form>
      </div>
    </div>
  </section>
</template>

<style scoped></style>
