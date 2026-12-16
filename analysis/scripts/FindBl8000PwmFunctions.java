// Recover candidate PWM call sites from a raw ARM64 Linux Image.
// Run inside Ghidra headless against the saved vendor Image; this script only
// reads the analysis database and writes a textual report to stdout.
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.symbol.Reference;
import ghidra.program.model.symbol.ReferenceIterator;
import java.nio.charset.StandardCharsets;

public class FindBl8000PwmFunctions extends GhidraScript {
	@Override
	protected void run() throws Exception {
		String[] needles = {
			"find pwm_src node failed",
			"find pwm_src address failed",
			"get pwm_src_addr=%x",
			"select clk_mm with pwm_src",
			"mtk_disp_pwm_config",
			"pwm_src_enabled"
		};
		DecompInterface decompiler = new DecompInterface();
		decompiler.openProgram(currentProgram);
		Address min = currentProgram.getMinAddress();
		Address max = currentProgram.getMaxAddress();

		for (String needle : needles) {
			byte[] bytes = needle.getBytes(StandardCharsets.US_ASCII);
			Address cursor = min;
			Address hit;
			while (cursor != null && (hit = currentProgram.getMemory()
					.findBytes(cursor, max, bytes, null, true, monitor)) != null) {
				println("STRING " + hit + " " + needle);
				ReferenceIterator refs = currentProgram.getReferenceManager()
					.getReferencesTo(hit);
				while (refs.hasNext()) {
					Reference ref = refs.next();
					Address from = ref.getFromAddress();
					Function function = currentProgram.getFunctionManager()
						.getFunctionContaining(from);
					println("  XREF " + from + " " + ref.getReferenceType()
						+ " function=" + (function == null ? "<none>"
							: function.getName() + "@" + function.getEntryPoint()));
					if (function != null && function.isThunk())
						function = function.getThunkedFunction(true);
					if (function != null) {
						DecompileResults result = decompiler.decompileFunction(
							function, 45, monitor);
						if (result.decompileCompleted()
								&& result.getDecompiledFunction() != null)
							println(result.getDecompiledFunction().getC());
						else
							println("  DECOMPILE_FAILED " + result.getErrorMessage());
					}
				}
				cursor = hit.add(1);
			}
		}
		decompiler.dispose();
	}
}
