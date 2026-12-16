import { defineRpc } from "@getpaseo/plugin";
import { z } from "zod";

/** Current Callmartine mode, read from the shared preferences file. */
export const getStateRpc = defineRpc({
  name: "callmartine.get",
  input: z.object({}),
  output: z.object({ enabled: z.boolean() }),
});

/** Flip Callmartine mode in the shared preferences file and return the new state. */
export const toggleRpc = defineRpc({
  name: "callmartine.toggle",
  input: z.object({}),
  output: z.object({ enabled: z.boolean() }),
});
