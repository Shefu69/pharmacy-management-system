function openModal(id) { document.getElementById(id).classList.add('open'); }
function closeModal(id) { document.getElementById(id).classList.remove('open'); }

document.addEventListener('click', (e) => {
  if (e.target.classList.contains('modal')) e.target.classList.remove('open');
});

 
document.addEventListener('submit', (e) => {
  const msg = e.target.dataset.confirm;
  if (msg && !confirm(msg)) e.preventDefault();
});

 
setTimeout(() => document.querySelectorAll('.flash').forEach(f => f.style.display = 'none'), 4500);