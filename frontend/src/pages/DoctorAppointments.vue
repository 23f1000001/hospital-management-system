<script setup>
import { ref, onMounted, computed } from "vue";
import { useRouter } from "vue-router";

const router = useRouter();
const apiBase = "http://127.0.0.1:5000";
const doctorId = ref(null);
const appointments = ref([]); // raw backend appointment array for this doctor
const assignedPatients = ref([]);
const patientSearch = ref("");
const loading = ref(false);
const errorMessage = ref("");
const assignedErrorMessage = ref("");
const assignedLoading = ref(false);
const showTreatmentModal = ref(false); //by default off until u toggle to add treatment
const selectedAppointmentId = ref(null); // store the appointment id we are adding treatment for, so we can link treatment to correct appointment when saving
const treatmentForm = ref({
  diagnosis: "",
  prescriptions: "",
  notes: "",
}); // used in modal form for adding treatment details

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

function getLoggedInUser() {
  const raw = localStorage.getItem("user");
  if (!raw) return null;
  try {
    return JSON.parse(raw);
  } catch {
    return null;
  }
}

async function resolveDoctorId(forceLookup = false) {
  const user = getLoggedInUser();
  if (!user?.id) {
    errorMessage.value = "User session not found. Please login again.";
    return false;
  }

  if (user.doctor_id && !forceLookup) {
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
  } catch (err) {
    errorMessage.value = "An error occurred while fetching appointments";
  } finally {
    loading.value = false;
  }
}

async function fetchAssignedPatients() {
  assignedErrorMessage.value = "";
  assignedLoading.value = true;
  if (!doctorId.value) {
    const ok = await resolveDoctorId(true);
    if (!ok) {
      assignedLoading.value = false;
      return;
    }
  }

  try {
    const q = patientSearch.value.trim();
    const path = q
      ? `${apiBase}/api/doctor/${doctorId.value}/assigned-patients?q=${encodeURIComponent(q)}`
      : `${apiBase}/api/doctor/${doctorId.value}/assigned-patients`;
    let res = await fetch(path);

    // If cached doctor_id in local storage is stale, refresh once and retry.
    if (res.status === 404) {
      const reOk = await resolveDoctorId(true);
      if (reOk) {
        const retryPath = q
          ? `${apiBase}/api/doctor/${doctorId.value}/assigned-patients?q=${encodeURIComponent(q)}`
          : `${apiBase}/api/doctor/${doctorId.value}/assigned-patients`;
        res = await fetch(retryPath);
      }
    }

    const data = await res.json();
    if (!res.ok) {
      assignedPatients.value = [];
      assignedErrorMessage.value =
        data.error || data.msg || "Failed to fetch assigned patients";
      return;
    }
    assignedPatients.value = Array.isArray(data) ? data : [];
    if (!assignedPatients.value.length && patientSearch.value.trim()) {
      assignedErrorMessage.value = "No patients matched your search.";
    }
  } catch {
    assignedPatients.value = [];
    assignedErrorMessage.value =
      "An error occurred while fetching assigned patients";
  } finally {
    assignedLoading.value = false;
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
    await fetchAssignedPatients();
  } catch (err) {
    errorMessage.value = "An error occurred while saving treatment";
  }
}

function goToTreatments() {
  router.push("/doctor/treatments");
}

onMounted(() => {
  resolveDoctorId().then((ok) => {
    if (ok) {
      fetchDoctorAppointments();
      fetchAssignedPatients();
    }
  });
});
</script>

<template>
  <section class="hms-page">
    <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
      <div>
        <h1 class="h5 mb-1">Doctor Appointments</h1>
        <p class="text-muted mb-0">Daily queue, upcoming visits, and patient assignment view.</p>
      </div>
      <div class="d-flex gap-2">
        <button class="btn btn-secondary btn-sm" @click="fetchDoctorAppointments">Refresh Appointments</button>
        <button class="btn btn-outline-primary btn-sm" @click="goToTreatments">Go to Treatments</button>
      </div>
    </div>

    <p v-if="loading" class="text-muted">Loading appointments...</p>
    <p v-if="errorMessage" class="text-danger">{{ errorMessage }}</p>

    <div class="card mb-3">
      <div class="card-body">
        <h2 class="h6">Assigned Patient Records</h2>
        <div class="d-flex gap-2 mb-2">
          <input v-model="patientSearch" class="form-control form-control-sm" placeholder="Search by patient name/email/id" />
          <button class="btn btn-secondary btn-sm" @click="fetchAssignedPatients">Search</button>
        </div>
        <p v-if="assignedLoading" class="text-muted small">Loading assigned records...</p>
        <p v-else-if="assignedErrorMessage" class="text-danger small">{{ assignedErrorMessage }}</p>
        <p v-else-if="!assignedPatients.length" class="text-muted small">No assigned patient records yet.</p>
        <div class="table-responsive" v-else>
          <table class="table table-sm">
            <thead>
              <tr>
                <th>Patient</th>
                <th>Email</th>
                <th>DOB</th>
                <th>Age</th>
                <th>Total Appointments</th>
                <th>Treatment Records</th>
                <th>Last Visit</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="p in assignedPatients" :key="p.patient_id">
                <td>{{ p.patient_name || `#${p.patient_id}` }}</td>
                <td>{{ p.patient_email || "-" }}</td>
                <td>{{ p.dob || "-" }}</td>
                <td>{{ calculateAgeYears(p.dob) }}</td>
                <td>{{ p.total_appointments }}</td>
                <td>{{ p.treatment_records }}</td>
                <td>{{ p.last_visit_date || "-" }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <div class="card mb-3">
      <div class="card-body">
        <h2 class="h6">Upcoming Appointments</h2>
        <p v-if="!loading && !upcomingAppointments.length" class="text-muted small">No upcoming appointments.</p>
        <div class="table-responsive" v-else-if="!loading">
          <table class="table table-sm">
            <thead>
              <tr><th>ID</th><th>Patient</th><th>Date</th><th>Slot</th><th>Status</th></tr>
            </thead>
            <tbody>
              <tr v-for="appt in upcomingAppointments" :key="`upcoming-${appt.id}`">
                <td>{{ appt.id }}</td>
                <td>{{ appt.patient_name || `Patient #${appt.patient_id}` }}</td>
                <td>{{ appt.date }}</td>
                <td>{{ appt.time_slot }}</td>
                <td>{{ appt.status }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <div class="card mb-3">
      <div class="card-body">
        <h2 class="h6">Today's Appointments</h2>
        <p v-if="!loading && !todayAppointments.length" class="text-muted small">No appointments for today.</p>
        <div class="table-responsive" v-else-if="!loading">
          <table class="table table-sm">
            <thead>
              <tr><th>ID</th><th>Patient</th><th>Date</th><th>Slot</th><th>Status</th><th>Action</th></tr>
            </thead>
            <tbody>
              <tr v-for="appt in todayAppointments" :key="appt.id">
                <td>{{ appt.id }}</td>
                <td>{{ appt.patient_name || `Patient #${appt.patient_id}` }}</td>
                <td>{{ appt.date }}</td>
                <td>{{ appt.time_slot }}</td>
                <td>{{ appt.status }}</td>
                <td>
                  <button class="btn btn-primary btn-sm" v-if="appt.status !== 'completed'" @click="openTreatmentModal(appt)">
                    Mark Done + Add Treatment
                  </button>
                  <span v-else class="text-muted small">Done</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <div class="card">
      <div class="card-body">
        <h2 class="h6">Past Appointments</h2>
        <p v-if="!loading && !pastAppointments.length" class="text-muted small">No past appointments.</p>
        <div class="table-responsive" v-else-if="!loading">
          <table class="table table-sm">
            <thead>
              <tr><th>ID</th><th>Patient</th><th>Date</th><th>Slot</th><th>Status</th></tr>
            </thead>
            <tbody>
              <tr v-for="appt in pastAppointments" :key="`past-${appt.id}`">
                <td>{{ appt.id }}</td>
                <td>{{ appt.patient_name || `Patient #${appt.patient_id}` }}</td>
                <td>{{ appt.date }}</td>
                <td>{{ appt.time_slot }}</td>
                <td>{{ appt.status }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <div v-if="showTreatmentModal" class="card mt-3">
      <div class="card-body">
        <h2 class="h6">Treatment Entry</h2>
        <form @submit.prevent="markDoneAndSaveTreatment" class="row g-2">
          <div class="col-12"><input v-model="treatmentForm.diagnosis" class="form-control" placeholder="Diagnosis" required /></div>
          <div class="col-12"><input v-model="treatmentForm.prescriptions" class="form-control" placeholder="Prescriptions" required /></div>
          <div class="col-12"><input v-model="treatmentForm.notes" class="form-control" placeholder="Notes" required /></div>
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
