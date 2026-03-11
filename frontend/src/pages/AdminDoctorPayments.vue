<script setup>
import { computed, onMounted, ref } from "vue";

const apiBase = "http://127.0.0.1:5000";

const loading = ref(false);
const errorMessage = ref("");
const successMessage = ref("");

const doctors = ref([]);
const selectedDoctorId = ref("");
const month = ref(new Date().toISOString().slice(0, 7));

const summaryRows = ref([]);
const historyRows = ref([]);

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

async function fetchSummary() {
  const params = new URLSearchParams();
  params.set("month", month.value);
  if (selectedDoctorId.value) params.set("doctor_id", selectedDoctorId.value);

  const res = await fetch(
    `${apiBase}/api/admin/doctor-payments/summary?${params.toString()}`,
  );
  const data = await res.json();
  if (!res.ok)
    throw new Error(data.error || data.msg || "Failed to fetch summary");
  summaryRows.value = Array.isArray(data) ? data : [];
}

async function fetchHistory() {
  if (!selectedDoctorId.value) {
    historyRows.value = [];
    return;
  }

  const res = await fetch(
    `${apiBase}/api/admin/doctor-payments/history/${selectedDoctorId.value}`,
  );
  const data = await res.json();
  if (!res.ok)
    throw new Error(data.error || data.msg || "Failed to fetch history");
  historyRows.value = Array.isArray(data) ? data : [];
}

async function generateMonthlySnapshot() {
  if (!selectedDoctorId.value) {
    errorMessage.value = "Please select a doctor first";
    return;
  }

  loading.value = true;
  errorMessage.value = "";
  successMessage.value = "";

  try {
    const res = await fetch(
      `${apiBase}/api/admin/doctor-payments/generate/${selectedDoctorId.value}`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ month: month.value }),
      },
    );
    const data = await res.json();
    if (!res.ok) {
      errorMessage.value =
        data.error || data.msg || "Failed to generate monthly snapshot";
      return;
    }

    successMessage.value = data.msg || "Monthly payment snapshot saved";
    await Promise.all([fetchSummary(), fetchHistory()]);
  } catch {
    errorMessage.value = "An error occurred while generating payment snapshot";
  } finally {
    loading.value = false;
  }
}

const currentSummary = computed(() => {
  if (!selectedDoctorId.value) return null;
  return (
    summaryRows.value.find(
      (r) => String(r.doctor_id) === selectedDoctorId.value,
    ) || null
  );
});

async function refreshAll() {
  loading.value = true;
  errorMessage.value = "";
  successMessage.value = "";

  try {
    await fetchDoctors();
    await Promise.all([fetchSummary(), fetchHistory()]);
  } catch (err) {
    errorMessage.value = err?.message || "Failed to load doctor payments page";
  } finally {
    loading.value = false;
  }
}

async function onDoctorChange() {
  await Promise.all([fetchSummary(), fetchHistory()]);
}

async function onMonthChange() {
  await fetchSummary();
}

onMounted(async () => {
  await refreshAll();
});
</script>

<template>
  <section>
    <h1>Admin Doctor Payments</h1>
    <p>
      Track monthly completed appointments, estimated payouts, and previously
      saved payment snapshots.
    </p>

    <p v-if="loading">Loading payment dashboard...</p>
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
        {{ doc.name }} (#{{ doc.doctor_id }})
      </option>
    </select>

    <label>Month:</label>
    <input type="month" v-model="month" @change="onMonthChange" />

    <button class="btn btn-secondary btn-sm" @click="refreshAll" :disabled="loading">Refresh</button>
    <button
      class="btn"
      @click="generateMonthlySnapshot"
      :disabled="loading || !selectedDoctorId"
    >
      Save Monthly Snapshot
    </button>

    <div v-if="currentSummary">
      <h2>Current Month Summary</h2>
      <ul>
        <li>
          Doctor: {{ currentSummary.doctor_name }} ({{
            currentSummary.specialization || "General"
          }})
        </li>
        <li>Month: {{ currentSummary.month }}</li>
        <li>Consult Fee: {{ currentSummary.consult_fee }}</li>
        <li>
          Completed Appointments: {{ currentSummary.completed_appointments }}
        </li>
        <li>Estimated Revenue: {{ currentSummary.estimated_revenue }}</li>
      </ul>
    </div>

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
    <p v-else>No snapshots saved yet for this doctor.</p>
  </section>
</template>

<style scoped></style>
