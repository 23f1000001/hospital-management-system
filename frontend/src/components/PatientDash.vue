<script setup>
import { useRouter } from "vue-router";

const router = useRouter();

const goToBookAppointment = () => {
  router.push("/patient/book-appointment");
};

const goToAppointments = () => {
  router.push("/patient/appointments");
};

const goToTreatments = () => {
  router.push("/patient/treatments");
};

const goToPrescriptions = () => {
  router.push("/patient/prescriptions");
};
</script>

<template>
  <div>
    <h1>Patient Dashboard</h1>
    <p>
      Welcome to the patient dashboard. Start by booking a slot and then track
      your care journey.
    </p>
    <button @click="goToBookAppointment">Book Appointment</button>
    <button @click="goToAppointments">My Appointments</button>
    <button @click="goToTreatments">My Treatments</button>
    <button @click="goToPrescriptions">My Prescriptions</button>
  </div>
</template>

<style scoped></style>
