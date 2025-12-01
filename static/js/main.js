// Main JS

document.addEventListener('DOMContentLoaded', function () {
    // Navbar scroll effect
    const navbar = document.querySelector('.navbar');

    window.addEventListener('scroll', function () {
        if (window.scrollY > 50) {
            navbar.classList.add('shadow');
        } else {
            navbar.classList.remove('shadow');
        }
    });

    // Add to cart animation (dummy) - REMOVED to allow form submission
    // const addToCartButtons = document.querySelectorAll('.btn-add-cart');
    // addToCartButtons.forEach(btn => {
    //     btn.addEventListener('click', function (e) {
    //         // e.preventDefault(); // This was blocking the form!
    //     });
    // });
});
