document.addEventListener("DOMContentLoaded", function () {

    const form = document.getElementById("inquiryForm");
    const message = document.getElementById("formMessage");
    const button = document.getElementById("submitBtn");

    if (!form || !message || !button) {
        return;
    }

    form.addEventListener("submit", async function (event) {

        event.preventDefault();

        const data = {
            name: form.elements["name"].value.trim(),
            phone: form.elements["phone"].value.trim(),
            service: form.elements["service"].value,
            message: form.elements["message"].value.trim()
        };

        if (!/^[0-9]{10}$/.test(data.phone)) {
            message.textContent = "Please enter a valid 10-digit mobile number.";
            message.style.color = "red";
            return;
        }

        button.disabled = true;
        button.textContent = "Submitting...";
        message.textContent = "";

        try {

            const response = await fetch("/api/inquiries", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify(data)
            });

            const result = await response.json();

            if (!response.ok) {
                throw new Error(
                    result.error || "Unable to submit your enquiry."
                );
            }

            message.textContent =
                "Thank you! Your enquiry has been submitted successfully.";

            message.style.color = "green";

            form.reset();

        } catch (error) {

            message.textContent =
                error.message || "Something went wrong. Please try again.";

            message.style.color = "red";

        } finally {

            button.disabled = false;
            button.textContent = "Submit Enquiry ↗";

        }

    });

});