const base = import.meta.env.VITE_API_BASE || '';
export async function api(path, body) {
  let response;
  try {
    response = await fetch(base + path, {method: body === undefined ? 'GET' : 'POST', headers: body === undefined ? {} : {'Content-Type':'application/json'}, body: body === undefined ? undefined : JSON.stringify(body)});
  } catch { throw new Error('تعذر الاتصال بخدمة المواصلات. حاول إعادة الاتصال.'); }
  const raw = await response.text();
  let data;
  try { data = JSON.parse(raw); } catch { const e = new Error('خدمة المواصلات غير متاحة حاليًا. حاول مرة أخرى.'); e.status = response.status; throw e; }
  if (!response.ok) { const e = new Error(typeof data?.detail === 'string' ? data.detail : 'تعذر إتمام الطلب. تحقق من الاختيارات وحاول مرة أخرى.'); e.status = response.status; throw e; }
  return data;
}
