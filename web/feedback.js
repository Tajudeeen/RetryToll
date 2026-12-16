el('feedback').onsubmit=async event=>{
  event.preventDefault()
  const button=el('sendFeedback')
  if(button.disabled)return
  button.disabled=true
  el('thanks').textContent='Sending…'
  try{
    const answers=Object.fromEntries(['role','overrun','intent'].map(id=>[id,el(id).value]))
    const response=await fetch('/backend/v1/feedback',{method:'POST',credentials:'omit',redirect:'error',
      headers:{'Content-Type':'application/json'},body:JSON.stringify(answers),signal:AbortSignal.timeout(30000)})
    if(response.status!==201||!(await response.json()).recorded)throw Error()
    el('feedback').hidden=true
    el('thanks').textContent='Thanks. Your answers have been counted.'
  }catch{el('thanks').textContent='No confirmation received. Your run is unaffected.';button.disabled=false}
}
