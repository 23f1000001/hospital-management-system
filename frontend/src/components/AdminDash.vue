<script setup>
import { useRouter } from "vue-router";
const router = useRouter();
const manageDoctors = () => {
  router.push("/admin/doctor-management");
};

const manageUsers = () => {
  router.push("/admin/user-management");
};

const viewDoctorRecords = () => {
  router.push("/admin/doctor-records");
};

const viewPatientRecords = () => {
  router.push("/admin/patient-records");
};

const viewUnifiedTimeline = () => {
  router.push("/admin/unified-timeline");
};

const viewAuditLogs = () => {
  router.push("/admin/audit-logs");
};

const viewDoctorPayments = () => {
  router.push("/admin/doctor-payments");
};
</script>

<template>
  <div>
    <h1>Admin Dashboard</h1>
    <p>
      Welcome to the admin dashboard! Here you can manage doctors, review system
      records, and monitor usage.
    </p>
    <button @click="manageDoctors">Manage Doctors</button>
    <button @click="manageUsers">Manage Users</button>
    <button @click="viewDoctorRecords">
      Doctor Appointments/Prescriptions
    </button>
    <button @click="viewPatientRecords">
      Patient Appointments/Prescriptions
    </button>
    <button @click="viewUnifiedTimeline">Unified Timeline</button>
    <button @click="viewAuditLogs">Audit Logs</button>
    <button @click="viewDoctorPayments">Doctor Payments</button>
  </div>
</template>

<style scoped></style>
