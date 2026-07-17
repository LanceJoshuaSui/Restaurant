document.addEventListener('DOMContentLoaded', () => {
    document.querySelectorAll('.toggle-password')
        .forEach(button => {
            button.addEventListener('click', () => {
                const input =
                    button.parentElement.querySelector('input');
                if (input.type === 'password') {
                    input.type = 'text';
                    button.textContent = '🙈';
                } else {
                    input.type = 'password';
                    button.textContent = '👁';
                }
            });
        });
});

document.addEventListener('DOMContentLoaded', () => {

    const profileBtn =
        document.querySelector('.profile-btn');

    const profileMenu =
        document.querySelector('.profile-menu');

    if(profileBtn){

        profileBtn.addEventListener('click', () => {

            profileMenu.classList.toggle('show');

        });

    }

});

// Dashboard Charts

if (window.monthlyOrders?.length) {

    const ctx = document.getElementById("ordersChart");

    new Chart(ctx, {

        type: "bar",

        data: {

            labels: window.monthlyOrders.map((row, i) => row.month || i + 1),

            datasets: [{

                label: "Orders",

                data: window.monthlyOrders.map(row => row.total),

                backgroundColor: "#ff7b00",

                borderRadius: 8

            }]

        },

        options: {

            responsive: true,

            maintainAspectRatio: false,

            plugins: {

                legend: {

                    display: false

                }

            }

        }

    });

}

if (window.monthlyRevenue?.length) {

    const ctx = document.getElementById("revenueChart");

    new Chart(ctx, {

        type: "line",

        data: {

            labels: window.monthlyRevenue.map((row, i) => row.month || i + 1),

            datasets: [{

                label: "Revenue",

                data: window.monthlyRevenue.map(row => row.revenue),

                borderColor: "#16a34a",

                backgroundColor: "rgba(22,163,74,.2)",

                fill: true,

                tension: .35

            }]

        },

        options: {

            responsive: true,

            maintainAspectRatio: false

        }

    });

}

if (window.orderStatus?.length) {

    const ctx = document.getElementById("statusChart");

    new Chart(ctx, {

        type: "doughnut",

        data: {

            labels: window.orderStatus.map(row => row.status),

            datasets: [{

                data: window.orderStatus.map(row => row.total),

                backgroundColor: [

                    "#f59e0b",
                    "#3b82f6",
                    "#10b981",
                    "#ef4444"

                ]

            }]

        },

        options: {

            responsive: true,

            maintainAspectRatio: false

        }

    });

}

document.addEventListener('DOMContentLoaded', () => {

    const sidebar =
        document.querySelector('.sidebar');

    if (
        localStorage.getItem(
            'sidebarCollapsed'
        ) === 'true'
    ) {
        sidebar.classList.add(
            'collapsed'
        );
    }

    document
        .querySelector('.sidebar-logo')
        .addEventListener('click', () => {

            sidebar.classList.toggle(
                'collapsed'
            );

            document.documentElement.classList.toggle(
                'sidebar-collapsed'
            );

            localStorage.setItem(
                'sidebarCollapsed',
                sidebar.classList.contains(
                    'collapsed'
                )
            );

        });

});

// Kitchen Real-Time Orders

const kitchenContainer =
    document.querySelector(
        '.kitchen-page'
    );

if (kitchenContainer) {

    const socket = io();

    socket.on(
        'new_order',
        function(data){

            const notification =
                document.createElement(
                    'div'
                );

            notification.className =
                'kitchen-notification';

            notification.innerHTML =
                '🍔 New Order #' +
                data.order_id;

            document.body.appendChild(
                notification
            );

            setTimeout(
                () => {
                    location.reload();
                },
                3000
            );

        }
    );

}