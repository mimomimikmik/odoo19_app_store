// Fungsi toggle untuk checkbox
function toggleSiteCodeField() {
    var checkbox = document.getElementById('is_representative');
    var container = document.getElementById('site_code_container');
    var input = document.getElementById('site_code');
    
    if (checkbox && checkbox.checked) {
        container.style.display = 'block';
        input.setAttribute('required', 'required');
        setTimeout(function() {
            input.focus();
        }, 150);
    } else {
        container.style.display = 'none';
        input.removeAttribute('required');
        input.value = '';
    }
}

// Jalankan saat DOM siap
document.addEventListener('DOMContentLoaded', function() {
    var checkbox = document.getElementById('is_representative');
    var container = document.getElementById('site_code_container');
    var input = document.getElementById('site_code');
    
    if (checkbox && checkbox.checked) {
        container.style.display = 'block';
        input.setAttribute('required', 'required');
    }
});