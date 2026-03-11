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
const performanceSeries = ref([]);

function exportPaymentsCsv() {
  const rows = [
    ["section", "month", "completed_appointments", "estimated_revenue", "booked_appointments", "consult_fee", "generated_at"],
  ];

  for (const row of performanceSeries.value) {
    rows.push([
      "performance",
      row.month || "",
      String(row.completed_appointments ?? ""),
      String(row.estimated_revenue ?? ""),
      "",
      "",
      "",
    ]);
  }

  if (overview.value) {
    rows.push([
      "overview",
      overview.value.month || month.value,
      String(overview.value.completed_appointments ?? ""),
      String(overview.value.estimated_revenue ?? ""),
      String(overview.value.booked_appointments ?? ""),
      String(overview.value.consult_fee ?? ""),
      new Date().toISOString(),
    ]);
  }

  const csv = rows.map((line) => line.map((cell) => `"${String(cell).replaceAll('"', '""')}"`).join(",")).join("\n");
  const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `doctor_payments_${doctorId.value || "na"}_${month.value}.csv`;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}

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

  if (user.doctor_id) {
    doctorId.value = Number(user.doctor_id);
    doctorName.value = user.username || `Doctor #${doctorId.value}`;
    return;
  }

  try {
    const data = await requestJson(`${apiBase}/api/doctor/by-user/${user.id}`);

    doctorId.value = data.doctor_id;
    doctorName.value = data.name || `Doctor #${data.doctor_id}`;
    const nextUser = { ...user, doctor_id: doctorId.value };
    localStorage.setItem("user", JSON.stringify(nextUser));
  } catch {
    errorMessage.value = "Doctor profile not found for current user.";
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
    await Promise.all([fetchOverview(), fetchPerformance()]);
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

onMounted(async () => {
  await resolveDoctorId();
  await refreshAll();
});
</script>

<template>
  <section class="hms-page">
    <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
      <div>
        <h1 class="h5 mb-1">My Payments and Performance</h1>
        <p class="text-muted mb-0">Doctor: {{ doctorName }}</p>
      </div>
      <div class="d-flex flex-wrap gap-2">
        <input type="month" class="form-control form-control-sm" style="width: 170px" v-model="month" @change="onMonthChange" />
        <button class="btn btn-secondary btn-sm" @click="refreshAll" :disabled="loading">Refresh</button>
        <button class="btn btn-outline-success btn-sm" @click="exportPaymentsCsv" :disabled="!overview && !performanceSeries.length">
          Export CSV
        </button>
      </div>
    </div>

    <p v-if="loading" class="text-muted">Loading payment dashboard...</p>
    <p v-if="errorMessage" class="text-danger">{{ errorMessage }}</p>
    <p v-if="successMessage" class="text-success">{{ successMessage }}</p>

    <div class="row g-3 mb-3" v-if="overview">
      <div class="col-6 col-md-4 col-xl-2"><div class="card"><div class="card-body py-2"><div class="small text-muted">Consult Fee</div><div class="fw-semibold">{{ overview.consult_fee }}</div></div></div></div>
      <div class="col-6 col-md-4 col-xl-2"><div class="card"><div class="card-body py-2"><div class="small text-muted">Completed</div><div class="fw-semibold">{{ overview.completed_appointments }}</div></div></div></div>
      <div class="col-6 col-md-4 col-xl-2"><div class="card"><div class="card-body py-2"><div class="small text-muted">Booked</div><div class="fw-semibold">{{ overview.booked_appointments }}</div></div></div></div>
      <div class="col-6 col-md-4 col-xl-2"><div class="card"><div class="card-body py-2"><div class="small text-muted">Cancelled</div><div class="fw-semibold">{{ overview.cancelled_appointments }}</div></div></div></div>
      <div class="col-12 col-md-8 col-xl-4"><div class="card"><div class="card-body py-2"><div class="small text-muted">Estimated Revenue</div><div class="fw-semibold">{{ overview.estimated_revenue }}</div></div></div></div>
    </div>

    <div class="card mb-3">
      <div class="card-body">
      <h2 class="h6">Performance Trend (Last 6 Months)</h2>
      <div class="table-responsive">
      <table v-if="performanceSeries.length" class="table table-sm">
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
    </div>
    <p v-if="!performanceSeries.length" class="text-muted small mb-0">No performance data yet.</p>
      </div>
    </div>
  </section>
</template>

<style scoped></style>
