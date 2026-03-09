<script setup>
import { onMounted, ref } from "vue";

const apiBase = "http://127.0.0.1:5000";

const loading = ref(false);
const errorMessage = ref("");
const successMessage = ref("");

const doctorId = ref(null);
const doctorName = ref("");
const month = ref(new Date().toISOString().slice(0, 7));

const overview = ref(null);
const historyRows = ref([]);
const performanceSeries = ref([]);

async function requestJson(url, options) {
  const res = await fetch(url, options);
  const contentType = res.headers.get("content-type") || "";

  if (!contentType.includes("application/json")) {
    const text = await res.text();
    throw new Error(
      `Backend returned non-JSON response (status ${res.status}). Please restart Flask server. Preview: ${text.slice(0, 80)}`,
    );
  }

  const data = await res.json();
  if (!res.ok) {
    throw new Error(
      data.error || data.msg || `Request failed with status ${res.status}`,
    );
  }

  return data;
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

async function resolveDoctorId() {
  const user = getLoggedInUser();
  if (!user?.id) {
    errorMessage.value = "User session not found. Please login again.";
    return;
  }

  try {
    const data = await requestJson(`${apiBase}/api/doctor/by-user/${user.id}`);

    doctorId.value = data.doctor_id;
    doctorName.value = data.name || `Doctor #${data.doctor_id}`;
  } catch {
    doctorId.value = 1;
    doctorName.value = "Doctor #1 (fallback)";
    errorMessage.value =
      "Doctor profile endpoint unavailable. Using fallback doctor id.";
  }
}

async function fetchOverview() {
  if (!doctorId.value) return;
  const params = new URLSearchParams({ month: month.value });
  const data = await requestJson(
    `${apiBase}/api/doctor/${doctorId.value}/payments/overview?${params.toString()}`,
  );
  overview.value = data;
}

async function fetchHistory() {
  if (!doctorId.value) return;
  const data = await requestJson(
    `${apiBase}/api/doctor/${doctorId.value}/payments/history`,
  );
  historyRows.value = Array.isArray(data) ? data : [];
}

async function fetchPerformance() {
  if (!doctorId.value) return;
  const data = await requestJson(
    `${apiBase}/api/doctor/${doctorId.value}/payments/performance?months=6`,
  );
  performanceSeries.value = Array.isArray(data.series) ? data.series : [];
}

async function refreshAll() {
  loading.value = true;
  errorMessage.value = "";
  successMessage.value = "";

  try {
    await Promise.all([fetchOverview(), fetchHistory(), fetchPerformance()]);
  } catch (err) {
    errorMessage.value =
      err?.message || "Failed to load doctor payment dashboard";
  } finally {
    loading.value = false;
  }
}

async function onMonthChange() {
  await fetchOverview();
}

async function saveMonthlySnapshot() {
  if (!doctorId.value) return;

  loading.value = true;
  errorMessage.value = "";
  successMessage.value = "";

  try {
    const data = await requestJson(
      `${apiBase}/api/doctor/${doctorId.value}/payments/generate`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ month: month.value }),
      },
    );

    successMessage.value = data.msg || "Monthly snapshot saved";
    await Promise.all([fetchOverview(), fetchHistory(), fetchPerformance()]);
  } catch (err) {
    errorMessage.value =
      err?.message || "An error occurred while saving monthly snapshot";
  } finally {
    loading.value = false;
  }
}

onMounted(async () => {
  await resolveDoctorId();
  await refreshAll();
});
</script>

<template>
  <section>
    <h1>My Payments and Performance</h1>
    <p>Doctor: {{ doctorName }}</p>

    <p v-if="loading">Loading payment dashboard...</p>
    <p v-if="errorMessage">{{ errorMessage }}</p>
    <p v-if="successMessage">{{ successMessage }}</p>

    <label>Month:</label>
    <input type="month" v-model="month" @change="onMonthChange" />

    <button @click="refreshAll" :disabled="loading">Refresh</button>
    <button @click="saveMonthlySnapshot" :disabled="loading || !doctorId">
      Save Monthly Snapshot
    </button>

    <div v-if="overview">
      <h2>Current Month Overview</h2>
      <ul>
        <li>Consult Fee: {{ overview.consult_fee }}</li>
        <li>Completed Appointments: {{ overview.completed_appointments }}</li>
        <li>Booked Appointments: {{ overview.booked_appointments }}</li>
        <li>Cancelled Appointments: {{ overview.cancelled_appointments }}</li>
        <li>Estimated Revenue: {{ overview.estimated_revenue }}</li>
      </ul>
    </div>

    <h2>Performance Trend (Last 6 Months)</h2>
    <table v-if="performanceSeries.length">
      <thead>
        <tr>
          <th>Month</th>
          <th>Completed Appointments</th>
          <th>Estimated Revenue</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="row in performanceSeries" :key="row.month">
          <td>{{ row.month }}</td>
          <td>{{ row.completed_appointments }}</td>
          <td>{{ row.estimated_revenue }}</td>
        </tr>
      </tbody>
    </table>
    <p v-else>No performance data yet.</p>

    <h2>Previous Payment Snapshots</h2>
    <table v-if="historyRows.length">
      <thead>
        <tr>
          <th>Month</th>
          <th>Total Appointments</th>
          <th>Total Revenue</th>
          <th>Saved At</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="row in historyRows" :key="row.report_id">
          <td>{{ row.month }}</td>
          <td>{{ row.total_appointments }}</td>
          <td>{{ row.total_revenue }}</td>
          <td>{{ row.created_at }}</td>
        </tr>
      </tbody>
    </table>
    <p v-else>No payment snapshots saved yet.</p>
  </section>
</template>

<style scoped></style>
