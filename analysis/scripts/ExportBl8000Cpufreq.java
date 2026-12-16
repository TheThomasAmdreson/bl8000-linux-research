// Export selected BL8000 vendor CPU DVFS routines from the saved Ghidra project.
// Read-only: emits decompiler output and instructions to stdout.
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.CodeUnit;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.Listing;

public class ExportBl8000Cpufreq extends GhidraScript {
	private static final String[][] ROUTINES = {
		{ "_mt_cpufreq_pdrv_probe", "0xffffff80088f5ea0" },
		{ "_mt_cpufreq_init", "0xffffff80088f6428" },
		{ "_mt_cpufreq_target", "0xffffff80088f68e8" },
		{ "_mt_cpufreq_get", "0xffffff80088f6cb0" },
		{ "_mt_cpufreq_dvfs_request_wrapper", "0xffffff80088f5910" },
		{ "_mt_cpufreq_set", "0xffffff80088f5c7c" },
		{ "mt_cpufreq_update_volt", "0xffffff80088f8f60" },
		{ "mt_cpufreq_update_cci_map_tbl", "0xffffff80088f8fec" },
		{ "mt_cpufreq_dts_map", "0xffffff80088fbd24" },
		{ "cpufreq_get_nr_clusters", "0xffffff80088fbf14" },
		{ "cpufreq_get_cluster_cpus", "0xffffff80088fbf1c" },
		{ "cpufreq_get_cluster_id", "0xffffff80088fbf70" },
		{ "smp_init_cpus", "0xffffff8009c2e7f4" },
		{ "smp_cpu_setup", "0xffffff8009c2ea18" },
		{ "smp_prepare_cpus", "0xffffff8009c2ea80" },
		{ "init_cpu_topology", "0xffffff8009c2ec14" },
		{ "topology_parse_cpu_capacity", "0xffffff8009c602a0" },
		{ "topology_update_cpu_topology", "0xffffff80088b1cd4" },
		{ "topology_normalize_cpu_scale", "0xffffff80088b1ce0" },
		{ "init_max_cpu_capacity", "0xffffff800827316c" },
	};

	@Override
	protected void run() throws Exception {
		DecompInterface decompiler = new DecompInterface();
		decompiler.openProgram(currentProgram);
		Listing listing = currentProgram.getListing();

		for (String[] routine : ROUTINES) {
			Address entry = currentProgram.getAddressFactory()
				.getDefaultAddressSpace().getAddress(routine[1]);
			Function function = currentProgram.getFunctionManager()
				.getFunctionAt(entry);
			if (function == null) {
				try {
					function = createFunction(entry, null);
				} catch (Exception e) {
					println("CREATE_FUNCTION_FAILED: " + e.getMessage());
				}
			}
			println("\n===== " + routine[0] + " @ " + entry + " =====");
			if (function == null) {
				function = currentProgram.getFunctionManager().getFunctionContaining(entry);
				if (function == null) {
					println("NO_FUNCTION; address label=" + currentProgram.getSymbolTable()
						.getPrimarySymbol(entry));
					continue;
				}
				println("CONTAINING_FUNCTION=" + function.getName() + " @ "
					+ function.getEntryPoint());
			}

			DecompileResults result = decompiler.decompileFunction(function, 90, monitor);
			if (result.decompileCompleted() && result.getDecompiledFunction() != null)
				println(result.getDecompiledFunction().getC());
			else
				println("DECOMPILE_FAILED: " + result.getErrorMessage());

			println("-- INSTRUCTIONS --");
			for (Instruction instruction : listing.getInstructions(function.getBody(), true)) {
				println(instruction.getAddress() + ": " + instruction);
			}
		}
		decompiler.dispose();
	}
}
