<script setup>
import { ref } from "vue";
import { useRouter } from "vue-router";

const router = useRouter();
const apiBase = "http://127.0.0.1:5000";

const form = ref({
  username: "",
  email: "",
  password: "",
  confirmPassword: "",
  contact_number: "",
  address: "",
  gender: "",
});

const loading = ref(false);
const errorMessage = ref("");
const successMessage = ref("");

async function handleSignup() {
  errorMessage.value = "";
  successMessage.value = "";

  if (form.value.password !== form.value.confirmPassword) {
    errorMessage.value = "Passwords do not match";
    return;
  }

  loading.value = true;

  try {
    const res = await fetch(`${apiBase}/auth/register`, {
      method: "POST",
      credentials: "include",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        username: form.value.username,
        email: form.value.email,
        password: form.value.password,
        contact_number: form.value.contact_number,
        address: form.value.address,
        gender: form.value.gender,
      }),
    });

    const data = await res.json();

    if (!res.ok) {
      errorMessage.value = data.error || "Signup failed";
      return;
    }

    successMessage.value = "Registration successful. Please login.";
    form.value = {
      username: "",
      email: "",
      password: "",
      confirmPassword: "",
      contact_number: "",
      address: "",
      gender: "",
    };

    setTimeout(() => {
      router.push("/login");
    }, 900);
  } catch {
    errorMessage.value = "An error occurred during signup";
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <section class="hms-page">
    <div class="row justify-content-center">
      <div class="col-12 col-md-8 col-lg-6">
        <div class="card">
          <div class="card-body">
            <h1 class="h5 mb-3">Patient Signup</h1>
            <p class="text-muted small">Create your patient account to book appointments.</p>

            <form class="row g-2" @submit.prevent="handleSignup">
              <div class="col-12 col-md-6">
                <label for="username" class="form-label">Username</label>
                <input id="username" v-model="form.username" class="form-control" required />
              </div>

              <div class="col-12 col-md-6">
                <label for="email" class="form-label">Email</label>
                <input id="email" v-model="form.email" type="email" class="form-control" required />
              </div>

              <div class="col-12 col-md-6">
                <label for="password" class="form-label">Password</label>
                <input id="password" v-model="form.password" type="password" class="form-control" minlength="6" required />
              </div>

              <div class="col-12 col-md-6">
                <label for="confirm" class="form-label">Confirm Password</label>
                <input id="confirm" v-model="form.confirmPassword" type="password" class="form-control" minlength="6" required />
              </div>

              <div class="col-12 col-md-6">
                <label for="contact" class="form-label">Contact (optional)</label>
                <input id="contact" v-model="form.contact_number" class="form-control" />
              </div>

              <div class="col-12 col-md-6">
                <label for="gender" class="form-label">Gender (optional)</label>
                <select id="gender" v-model="form.gender" class="form-select">
                  <option value="">Select</option>
                  <option value="male">Male</option>
                  <option value="female">Female</option>
                  <option value="other">Other</option>
                </select>
              </div>

              <div class="col-12">
                <label for="address" class="form-label">Address (optional)</label>
                <input id="address" v-model="form.address" class="form-control" />
              </div>

              <div class="col-12 d-flex gap-2 mt-2">
                <button class="btn btn-primary btn-sm" type="submit" :disabled="loading">
                  {{ loading ? "Creating account..." : "Sign Up" }}
                </button>
                <router-link class="btn btn-outline-secondary btn-sm" to="/login">Back to Login</router-link>
              </div>
            </form>

            <p v-if="errorMessage" class="text-danger small mt-3 mb-0">{{ errorMessage }}</p>
            <p v-if="successMessage" class="text-success small mt-3 mb-0">{{ successMessage }}</p>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>

<style scoped></style>
