<script setup>
import { onMounted, ref } from "vue";
import { useRouter } from "vue-router";

const router = useRouter();
const apiBase = "http://localhost:5000";

const loading = ref(false);
const errorMessage = ref("");
const departments = ref([]);
const upcomingAppointments = ref([]);
const historyRows = ref([]);
const doctorDetails = ref(null);
const forcingDaily = ref(false);
const forcingMonthly = ref(false);
const devDate = ref(new Date().toISOString().slice(0, 10));
const devMonth = ref(new Date().toISOString().slice(0, 7));
const devResultMessage = ref("");
const devErrorMessage = ref("");
const navRows = [
  { label: "Book Appointment", route: "/patient/book-appointment" },
  { label: "My Appointments", route: "/patient/appointments" },
  { label: "My Treatments", route: "/patient/treatments" },
];

const openRoute = (route) => {
  router.push(route);
};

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
  if (!user?.id) return null;
  if (user.patient_id) return Number(user.patient_id);

  const res = await fetch(`${apiBase}/api/patient/by-user/${user.id}`);
  const data = await res.json();
  if (!res.ok || !data?.patient_id) return null;

  const nextUser = { ...user, patient_id: Number(data.patient_id) };
  localStorage.setItem("user", JSON.stringify(nextUser));
  return Number(data.patient_id);
}

async function fetchDashboard() {
  loading.value = true;
  errorMessage.value = "";
  try {
    const patientId = await resolvePatientId();
    if (!patientId) {
      errorMessage.value = "Patient profile missing";
      return;
    }

    const res = await fetch(`${apiBase}/api/patient/${patientId}/dashboard/overview`);
    const data = await res.json();
    if (!res.ok) {
      errorMessage.value = data.error || data.msg || "Failed to load patient dashboard";
      return;
    }

    departments.value = Array.isArray(data.departments) ? data.departments : [];
    upcomingAppointments.value = Array.isArray(data.upcoming_appointments)
      ? data.upcoming_appointments
      : [];
    historyRows.value = Array.isArray(data.history) ? data.history : [];
    doctorDetails.value = data.doctor_details || null;
  } catch {
    errorMessage.value = "Unable to load dashboard data";
  } finally {
    loading.value = false;
  }
}

async function forceDailyAlerts() {
  forcingDaily.value = true;
  devResultMessage.value = "";
  devErrorMessage.value = "";
  try {
    const res = await fetch(`${apiBase}/api/patient/dev/alerts/force-daily`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ date: devDate.value }),
      credentials: "include",
    });
    const data = await res.json();
    if (!res.ok) {
      devErrorMessage.value = data.error || data.msg || "Failed to run daily alert";
      return;
    }
    devResultMessage.value = `Daily forced for ${data.result?.date || devDate.value}. One CSV email sent: ${data.result?.sent ?? 0}, Failed: ${data.result?.failed ?? 0}`;
  } catch {
    devErrorMessage.value = "Failed to run daily alert";
  } finally {
    forcingDaily.value = false;
  }
}

async function forceMonthlyAlerts() {
  forcingMonthly.value = true;
  devResultMessage.value = "";
  devErrorMessage.value = "";
  try {
    const res = await fetch(`${apiBase}/api/patient/dev/alerts/force-monthly`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ month: devMonth.value }),
      credentials: "include",
    });
    const data = await res.json();
    if (!res.ok) {
      devErrorMessage.value = data.error || data.msg || "Failed to run monthly alert";
      return;
    }
    devResultMessage.value = `Monthly forced for ${data.result?.month || devMonth.value}. One CSV email sent: ${data.result?.sent ?? 0}, Failed: ${data.result?.failed ?? 0}`;
  } catch {
    devErrorMessage.value = "Failed to run monthly alert";
  } finally {
    forcingMonthly.value = false;
  }
}

onMounted(fetchDashboard);
</script>

<template>
  <section class="hms-page">
    <header class="card mb-3">
      <div class="card-body d-flex flex-wrap justify-content-between align-items-center gap-2">
        <div>
          <h2 class="h5 mb-1">Patient Dashboard</h2>
          <p class="text-muted mb-0">Appointments, treatment history, and doctor details.</p>
        </div>
        <button class="btn btn-primary btn-sm" @click="openRoute('/patient/book-appointment')">Book New Appointment</button>
      </div>
    </header>

    <p v-if="loading" class="text-muted">Loading dashboard...</p>
    <p v-if="errorMessage" class="text-danger">{{ errorMessage }}</p>

    <div class="card mb-3">
      <div class="card-body">
        <h3 class="h6">Quick Navigation</h3>
        <div class="list-group">
      <button
        v-for="row in navRows"
        :key="row.route"
        class="list-group-item list-group-item-action d-flex justify-content-between align-items-center"
        @click="openRoute(row.route)"
      >
        <span>{{ row.label }}</span>
        <span class="text-muted">></span>
      </button>
        </div>
      </div>
    </div>

    <article class="card mb-3">
      <div class="card-body">
      <h3 class="h6">test</h3>
      <p class="small text-muted mb-2">
        Forced daily and monthly CSV to burner acc email address.
      </p>
      <div class="row g-2 mb-2">
        <div class="col-12 col-md-4">
          <label class="form-label small">Force Daily Date</label>
          <input v-model="devDate" type="date" class="form-control form-control-sm" />
        </div>
        <div class="col-12 col-md-4">
          <label class="form-label small">Force Monthly (YYYY-MM)</label>
          <input v-model="devMonth" type="month" class="form-control form-control-sm" />
        </div>
        <div class="col-12 col-md-4 d-flex align-items-end gap-2">
          <button class="btn btn-outline-primary btn-sm" @click="forceDailyAlerts" :disabled="forcingDaily || forcingMonthly">
            {{ forcingDaily ? "Running Daily..." : "Force Daily Alert" }}
          </button>
          <button class="btn btn-outline-secondary btn-sm" @click="forceMonthlyAlerts" :disabled="forcingDaily || forcingMonthly">
            {{ forcingMonthly ? "Running Monthly..." : "Force Monthly Alert" }}
          </button>
        </div>
      </div>
      <p v-if="devResultMessage" class="small text-success mb-0">{{ devResultMessage }}</p>
      <p v-if="devErrorMessage" class="small text-danger mb-0">{{ devErrorMessage }}</p>
      </div>
    </article>

    <article class="card mb-3">
      <div class="card-body">
      <h3 class="h6">Departments</h3>
      <div class="action-row">
        <button
          v-for="dept in departments"
          :key="dept.name"
          class="btn btn-outline-secondary btn-sm"
          @click="openRoute('/patient/book-appointment')"
        >
          {{ dept.name }}
        </button>
        <span v-if="!departments.length">No departments</span>
      </div>
      </div>
    </article>

    <article class="card mb-3">
      <div class="card-body">
      <h3 class="h6">Upcoming Appointments</h3>
      <div class="table-responsive">
      <table class="table table-sm">
        <thead>
          <tr><th>No.</th><th>Date</th><th>Doctor</th><th>Status</th></tr>
        </thead>
        <tbody>
          <tr v-if="!upcomingAppointments.length"><td colspan="4">No upcoming appointments</td></tr>
          <tr v-for="appt in upcomingAppointments" :key="appt.appointment_id">
            <td>{{ appt.appointment_id }}</td>
            <td>{{ appt.date }}</td>
            <td>{{ appt.doctor_name || "-" }}</td>
            <td>{{ appt.status }}</td>
          </tr>
        </tbody>
      </table>
      </div>
      </div>
    </article>

    <article class="card mb-3">
      <div class="card-body">
      <h3 class="h6">Doctor Details</h3>
      <p class="mb-1">{{ doctorDetails?.name || "No doctor focus yet" }}</p>
      <p class="mb-1 text-muted">{{ doctorDetails?.specialization || "General" }}</p>
      <p class="mb-1 text-muted"><strong>Profile:</strong> {{ doctorDetails?.profile || "No doctor profile available" }}</p>
      <p class="mb-0 text-muted"><strong>Description:</strong> {{ doctorDetails?.description || "No doctor description available" }}</p>
      </div>
    </article>

    <article class="card">
      <div class="card-body">
      <div class="d-flex justify-content-between align-items-center mb-2">
        <h3 class="h6 mb-0">Patient History</h3>
        <button class="btn btn-secondary btn-sm" @click="openRoute('/patient/treatments')">See All</button>
      </div>
      <div class="table-responsive">
      <table class="table table-sm">
        <thead>
          <tr><th>Visit No.</th><th>Date</th><th>Diagnosis</th><th>Doctor</th></tr>
        </thead>
        <tbody>
          <tr v-if="!historyRows.length"><td colspan="4">No visit history</td></tr>
          <tr v-for="row in historyRows" :key="row.appointment_id">
            <td>{{ row.appointment_id }}</td>
            <td>{{ row.date }}</td>
            <td>{{ row.diagnosis || "-" }}</td>
            <td>{{ row.doctor_name || "-" }}</td>
          </tr>
        </tbody>
      </table>
      </div>
      </div>
    </article>
  </section>
</template>
