import {afterEach, expect, it, vi} from "vitest";
import {api} from "./api";

afterEach(() => vi.unstubAllGlobals());

it("returns successful response data", async () => {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ok:true, json:async()=>({leads:3})}));
  await expect(api("/overview")).resolves.toEqual({leads:3});
});

it("shows the server error message", async () => {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ok:false,status:409,json:async()=>({detail:"Email already exists"})}));
  await expect(api("/leads","POST",{})).rejects.toThrow("Email already exists");
});

it("handles non-JSON errors", async () => {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ok:false,status:502,json:async()=>{throw new Error()}}));
  await expect(api("/leads")).rejects.toThrow("502");
});
