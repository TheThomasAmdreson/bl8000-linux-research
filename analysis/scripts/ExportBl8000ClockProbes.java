// Export stock BL8000 MediaTek clock-provider probes from the imported Image.
// This is read-only and only decompiles existing Ghidra function boundaries.
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;

public class ExportBl8000ClockProbes extends GhidraScript {
	private static final String[][] ROUTINES = {
		{ "clk_mt6877_top_probe", "0xffffff80086c1d58" },
		{ "clk_mt6877_ifrao_probe", "0xffffff80086c1cb8" },
		{ "clk_mt6877_pll_registration", "0xffffff80086c1900" },
		{ "mtk_clk_register_factors", "0xffffff80086be7c4" },
		{ "mtk_clk_register_gates", "0xffffff80086be86c" },
		{ "mtk_clk_register_muxes", "0xffffff80086c0d00" },
	};

	@Override
	protected void run() throws Exception {
		DecompInterface decompiler = new DecompInterface();
		decompiler.openProgram(currentProgram);
		for (String[] routine : ROUTINES) {
			Address entry = currentProgram.getAddressFactory()
				.getDefaultAddressSpace().getAddress(routine[1]);
			Function function = currentProgram.getFunctionManager().getFunctionAt(entry);
			println("\n===== " + routine[0] + " @ " + entry + " =====");
			if (function == null) {
				println("NO_FUNCTION_AT_ENTRY");
				continue;
			}
			DecompileResults result = decompiler.decompileFunction(function, 90, monitor);
			if (result.decompileCompleted() && result.getDecompiledFunction() != null)
				println(result.getDecompiledFunction().getC());
			else
				println("DECOMPILE_FAILED: " + result.getErrorMessage());
			println("-- INSTRUCTIONS --");
			for (Instruction instruction : currentProgram.getListing()
				.getInstructions(function.getBody(), true))
				println(instruction.getAddress() + ": " + instruction);
		}
		decompiler.dispose();
	}
}
