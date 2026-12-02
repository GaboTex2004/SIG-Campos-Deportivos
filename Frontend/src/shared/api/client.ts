export class ApiError extends Error { constructor(public code:string){super(code)} }
export async function get<T>(url:string, signal?:AbortSignal):Promise<T>{
 const response=await fetch(url,{signal});
 if(!response.ok){const body=await response.json().catch(()=>({})); throw new ApiError(body.detail?.code || 'SERVER_ERROR');}
 return response.json();
}