import { createRouter, createWebHistory } from "vue-router";

import HomePage from "@/pages/HomePage.vue";
import Login from "@/pages/Login.vue";
import Signup from "@/pages/Signup.vue";
import AdminDoctorManagement from "@/pages/AdminDoctorManagement.vue";
import AdminUserManagement from "@/pages/AdminUserManagement.vue";
import AdminPatientRecords from "@/pages/AdminPatientRecords.vue";
import AdminUnifiedTimeline from "@/pages/AdminUnifiedTimeline.vue";
import AdminAuditLogs from "@/pages/AdminAuditLogs.vue";
import AdminDoctorPayments from "@/pages/AdminDoctorPayments.vue";
import DoctorAvailabilities from "@/pages/DoctorAvailabilities.vue";
import DoctorAppointments from "@/pages/DoctorAppointments.vue";
import DoctorPrescriptions from "@/pages/DoctorPrescriptions.vue";
import DoctorTreatments from "@/pages/DoctorTreatments.vue";
import DoctorPayments from "@/pages/DoctorPayments.vue";
import PatientBookAppointment from "@/pages/PatientBookAppointment.vue";
import PatientAppointments from "@/pages/PatientAppointments.vue";
import PatientTreatments from "@/pages/PatientTreatments.vue";

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: "/",
      name: "home",
      component: HomePage,
      meta: { requiresAuth: true },
    },
    { path: "/login", name: "login", component: Login },
    { path: "/signup", name: "signup", component: Signup },
    {
      path: "/admin/doctor-management",
      name: "admin-doctor-management",
      component: AdminDoctorManagement,
    },
    {
      path: "/admin/user-management",
      name: "admin-user-management",
      component: AdminUserManagement,
    },
    {
      path: "/admin/patient-records",
      name: "admin-patient-records",
      component: AdminPatientRecords,
    },
    {
      path: "/admin/unified-timeline",
      name: "admin-unified-timeline",
      component: AdminUnifiedTimeline,
    },
    {
      path: "/admin/audit-logs",
      name: "admin-audit-logs",
      component: AdminAuditLogs,
    },
    {
      path: "/admin/doctor-payments",
      name: "admin-doctor-payments",
      component: AdminDoctorPayments,
    },
    {
      path: "/doctor/availabilities",
      name: "doctor-availabilities",
      component: DoctorAvailabilities,
    },
    {
      path: "/doctor/appointments",
      name: "doctor-appointments",
      component: DoctorAppointments,
    },
    {
      path: "/doctor/prescriptions",
      name: "doctor-prescriptions",
      component: DoctorPrescriptions,
    },
    {
      path: "/doctor/treatments",
      name: "doctor-treatments",
      component: DoctorTreatments,
    },
    {
      path: "/doctor/payments",
      name: "doctor-payments",
      component: DoctorPayments,
    },
    {
      path: "/patient/book-appointment",
      name: "patient-book-appointment",
      component: PatientBookAppointment,
    },
    {
      path: "/patient/appointments",
      name: "patient-appointments",
      component: PatientAppointments,
    },
    {
      path: "/patient/treatments",
      name: "patient-treatments",
      component: PatientTreatments,
    },
  ],
});

router.beforeEach((to) => {
  const raw = localStorage.getItem("user");
  const isLoggedIn = !!raw;

  let currentRole = "";
  if (raw) {
    try {
      currentRole = (JSON.parse(raw)?.role || "").toLowerCase();
    } catch {
      currentRole = "";
    }
  }

  if (to.meta.requiresAuth && !isLoggedIn) {
    return { name: "login" };
  }

  if (to.path.startsWith("/admin") && currentRole !== "admin") {
    return isLoggedIn ? { name: "home" } : { name: "login" };
  }

  if (to.path.startsWith("/doctor") && !["doctor", "admin"].includes(currentRole)) {
    return isLoggedIn ? { name: "home" } : { name: "login" };
  }

  if (to.path.startsWith("/patient") && !["patient", "admin"].includes(currentRole)) {
    return isLoggedIn ? { name: "home" } : { name: "login" };
  }

  if (to.name === "login" && isLoggedIn) {
    return { name: "home" };
  }

  return true;
});

export default router;
