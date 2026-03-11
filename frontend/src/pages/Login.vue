<script setup>
import { ref } from "vue";
import { useRouter } from "vue-router";
const router = useRouter();

const email = ref("");
const password = ref("");
const loading = ref(false);
const errorMessage = ref("");

async function handleLogin() {
  loading.value = true;
  errorMessage.value = "";

  try {
    const res = await fetch("http://127.0.0.1:5000/auth/login", {
      method: "POST",
      credentials: "include",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        email: email.value,
        password: password.value,
      }),
    });

    const data = await res.json();

    if (!res.ok) {
      errorMessage.value = data.error || "Login failed";
      return;
    }

    localStorage.setItem(
      "user",
      JSON.stringify({
        id: data.id,
        username: data.username,
        email: data.email,
        role: data.role,
        roles: data.roles || [],
        doctor_id: data.doctor_id || null,
        patient_id: data.patient_id || null,
      }),
    );

    router.push("/");
  } catch (err) {
    errorMessage.value = "An error occurred during login";
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <section class="hms-page">
    <div class="row justify-content-center">
      <div class="col-12 col-sm-10 col-md-6 col-lg-4">
        <div class="card">
          <div class="card-body">
            <h1 class="h5 mb-3">Login</h1>

            <form @submit.prevent="handleLogin" class="d-grid gap-3">
              <div>
                <label class="form-label" for="email">Email or Username</label>
                <input id="email" v-model="email" class="form-control" placeholder="Enter email or username" required />
              </div>

              <div>
                <label class="form-label" for="password">Password</label>
                <input
                  id="password"
                  v-model="password"
                  type="password"
                  class="form-control"
                  placeholder="Enter password"
                  required
                />
              </div>

              <button class="btn btn-primary" type="submit" :disabled="loading">
                {{ loading ? "Logging in..." : "Login" }}
              </button>
            </form>

            <p v-if="errorMessage" class="text-danger small mt-3 mb-0">{{ errorMessage }}</p>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>
