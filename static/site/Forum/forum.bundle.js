// Forum frontend script — uses main app API at /api/forum/posts
const apiBase = '/api/forum/posts';

function esc(s){ return String(s||'').replace(/[&<>]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;'}[c])); }

let currentPage = 1;
const postsPerPage = 10;
let allPosts = [];

document.addEventListener('DOMContentLoaded', ()=>{
  // Wire post button (page uses inputs rather than a form)
  const postBtn = document.getElementById('postBtn');
  const clearBtn = document.getElementById('clearBtn');
  if(postBtn){ postBtn.addEventListener('click', createPost); }
  if(clearBtn){ clearBtn.addEventListener('click', ()=>{
    const title = document.getElementById('title'); const author = document.getElementById('author'); const content = document.getElementById('content');
    if(title) title.value=''; if(author) author.value=''; if(content) content.value='';
  }); }

  const doSearch = document.getElementById('doSearch');
  if(doSearch){ doSearch.addEventListener('click', ()=>{ currentPage=1; loadPosts(true); }); }

  // Wire sort and filter changes
  const sortEl = document.getElementById('sort');
  const categoryFilterEl = document.getElementById('categoryFilter');
  const authorFilterEl = document.getElementById('authorFilter');
  if(sortEl){ sortEl.addEventListener('change', ()=>{ currentPage=1; loadPosts(true); }); }
  if(categoryFilterEl){ categoryFilterEl.addEventListener('change', ()=>{ currentPage=1; loadPosts(true); }); }
  if(authorFilterEl){ authorFilterEl.addEventListener('change', ()=>{ currentPage=1; loadPosts(true); }); }

  // Wire pagination
  const prevBtn = document.getElementById('prevBtn');
  const nextBtn = document.getElementById('nextBtn');
  if(prevBtn){ prevBtn.addEventListener('click', ()=>{ if(currentPage>1){ currentPage--; renderPosts(); updatePaginationUI(); } }); }
  if(nextBtn){ nextBtn.addEventListener('click', ()=>{ const totalPages = Math.ceil(allPosts.length / postsPerPage); if(currentPage < totalPages){ currentPage++; renderPosts(); updatePaginationUI(); } }); }

  loadPosts();
});

async function createPost(){
  const titleEl = document.getElementById('title');
  const authorEl = document.getElementById('author');
  const contentEl = document.getElementById('content');
  const categoryEl = document.getElementById('category');
  const statusEl = document.getElementById('status');
  if(statusEl) statusEl.textContent = '';
  const title = titleEl ? titleEl.value.trim() : '';
  const content = contentEl ? contentEl.value.trim() : '';
  const author = authorEl ? authorEl.value.trim() : 'Anonymous';
  const category = categoryEl ? categoryEl.value : 'general';
  if(!title || !content){ if(statusEl) statusEl.textContent = 'Add title and content'; return; }
  const payload = { title: title.slice(0,200), content: content.slice(0,5000), author, category };
  try{
    const r = await fetch(apiBase, { method:'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify(payload) });
    const j = await r.json().catch(()=>null);
    if(r.status === 201){ showToast('Posted'); if(titleEl) titleEl.value=''; if(contentEl) contentEl.value=''; loadPosts(true); }
    else { showToast((j && (j.error||j.message)) || 'Post failed'); if(statusEl) statusEl.textContent = (j && (j.error||j.message)) || 'Post failed'; }
  }catch(e){ showToast('Network error'); if(statusEl) statusEl.textContent = 'Network error'; }
}

async function loadPosts(forceRefresh=false){
  try{
    const q = (document.getElementById('q') || {}).value || '';
    const sort = (document.getElementById('sort') || {}).value || 'new';
    const categoryFilter = (document.getElementById('categoryFilter') || {}).value || 'all';
    const authorFilter = (document.getElementById('authorFilter') || {}).value || '';
    const r = await fetch(apiBase);
    const body = await r.json();
    const posts = Array.isArray(body) ? body : (body.posts || []);
    allPosts = posts.slice(); // Store all posts

    // Filter
    let filtered = allPosts.slice();
    if(q){ const qq = q.toLowerCase(); filtered = filtered.filter(p => (p.title||'').toLowerCase().includes(qq) || (p.content||'').toLowerCase().includes(qq)); }
    if(categoryFilter && categoryFilter !== 'all'){ filtered = filtered.filter(p => (p.category||'').toLowerCase() === categoryFilter.toLowerCase()); }
    if(authorFilter){ const af = authorFilter.toLowerCase(); filtered = filtered.filter(p => (p.author||'').toLowerCase().includes(af)); }

    // Sort
    if(sort === 'new'){ filtered.sort((a,b)=> new Date(b.created_at||b.timestamp||0) - new Date(a.created_at||a.timestamp||0)); }
    else if(sort === 'old'){ filtered.sort((a,b)=> new Date(a.created_at||a.timestamp||0) - new Date(b.created_at||b.timestamp||0)); }
    else if(sort === 'mostvoted'){ filtered.sort((a,b)=> (b.votes||0) - (a.votes||0)); }

    allPosts = filtered; // Update with filtered/sorted
    currentPage = 1; // Reset to first page
    renderPosts();
    updatePaginationUI();
  }catch(e){ const container = document.getElementById('forumPosts'); if(container) container.innerHTML = '<div class="card">Failed to load posts</div>'; }
}

function renderPosts(){
  const container = document.getElementById('forumPosts');
  if(!container) return;
  container.innerHTML = '';

  if(!allPosts || allPosts.length === 0){
    container.innerHTML = '<div class="card small">No posts match your filters. Try adjusting them!</div>';
    return;
  }

  // Paginate
  const start = (currentPage - 1) * postsPerPage;
  const end = start + postsPerPage;
  const pagePosts = allPosts.slice(start, end);

  pagePosts.forEach(p=>{
    const el = document.createElement('article'); el.className = 'post card';
    const initials = (p.author||'A').split(' ').map(x=>x[0]).slice(0,2).join('').toUpperCase();
    const excerpt = (p.content||'').replace(/<[^>]+>/g,'').slice(0,320);
    const time = new Date(p.created_at||p.timestamp||Date.now()).toLocaleString();

    const avatar = document.createElement('div'); avatar.className = 'avatar'; avatar.textContent = esc(initials);
    const main = document.createElement('div'); main.className = 'post-main';
    const header = document.createElement('div'); header.style.display='flex'; header.style.alignItems='center'; header.style.gap='8px';
    const title = document.createElement('h3'); title.className='title'; title.textContent = p.title || '';
    const badge = document.createElement('span'); badge.className='badge'; badge.textContent = p.category || 'General';
    header.appendChild(title); header.appendChild(badge);
    const meta = document.createElement('div'); meta.className='meta'; meta.textContent = `by ${p.author || 'Anonymous'} • ${time}`;
    const pEx = document.createElement('p'); pEx.className='excerpt'; pEx.textContent = excerpt + ((p.content||'').length>320 ? '...' : '');
    const actions = document.createElement('div'); actions.style.marginTop = '8px';
    const btn = document.createElement('button'); btn.className='btn'; btn.textContent='View'; btn.addEventListener('click', ()=>openPost(p._id || p.id || ''));
    actions.appendChild(btn);
    main.appendChild(header); main.appendChild(meta); main.appendChild(pEx); main.appendChild(actions);
    el.appendChild(avatar); el.appendChild(main);
    container.appendChild(el);
  });
}

function updatePaginationUI(){
  const pageNumEl = document.getElementById('pageNum');
  const pageTotalEl = document.getElementById('pageTotal');
  const pageButtonsEl = document.getElementById('pageButtons');
  const prevBtn = document.getElementById('prevBtn');
  const nextBtn = document.getElementById('nextBtn');

  const totalPages = Math.ceil(allPosts.length / postsPerPage);
  if(pageNumEl) pageNumEl.textContent = currentPage;
  if(pageTotalEl) pageTotalEl.textContent = totalPages;

  if(pageButtonsEl){
    pageButtonsEl.innerHTML = '';
    const maxButtons = 5;
    const startPage = Math.max(1, currentPage - Math.floor(maxButtons / 2));
    const endPage = Math.min(totalPages, startPage + maxButtons - 1);
    for(let i = startPage; i <= endPage; i++){
      const btn = document.createElement('button');
      btn.className = 'btn';
      btn.textContent = i;
      if(i === currentPage) btn.classList.add('active');
      btn.addEventListener('click', ()=>{ currentPage = i; renderPosts(); updatePaginationUI(); });
      pageButtonsEl.appendChild(btn);
    }
  }

  if(prevBtn) prevBtn.disabled = currentPage <= 1;
  if(nextBtn) nextBtn.disabled = currentPage >= totalPages;
}

function openPost(id){ if(!id) return; fetch(apiBase + '?id=' + encodeURIComponent(id)).then(r=>r.json()).then(j=>{ const p=(j.posts&&j.posts[0])||j.post||j; if(p){ alert(`Title: ${p.title}\nAuthor: ${p.author || 'Anonymous'}\n\n${p.content}`); } }).catch(()=>showToast('Failed to load post'));
}

function showToast(msg){ const t=document.createElement('div'); t.className = 'toast'; t.textContent = msg; document.body.appendChild(t); setTimeout(()=>t.remove(),3000); }
