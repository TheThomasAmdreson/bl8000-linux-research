// List already-defined function names matching one or more case-insensitive substrings.
// Run against an existing analyzed Ghidra project with -readOnly -noanalysis.
import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.FunctionIterator;

public class ExportNamedFunctions extends GhidraScript {
	@Override
	protected void run() throws Exception {
		String[] needles = getScriptArgs();
		FunctionIterator functions = currentProgram.getFunctionManager()
			.getFunctions(true);
		while (functions.hasNext()) {
			Function function = functions.next();
			String name = function.getName(true);
			for (String needle : needles) {
				if (name.toLowerCase().contains(needle.toLowerCase())) {
					println(function.getEntryPoint() + " " + name + " " +
						function.getBody());
					break;
				}
			}
		}
	}
}
