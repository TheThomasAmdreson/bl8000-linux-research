// Export references to exact Image functions from an existing analyzed Ghidra project.
// Run headless with -readOnly -noanalysis and pass one or more function VAs.
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.symbol.Reference;
import ghidra.program.model.symbol.ReferenceIterator;
import ghidra.program.model.listing.Function;

public class ExportCallers extends GhidraScript {
	@Override
	protected void run() throws Exception {
		for (String arg : getScriptArgs()) {
			Address target = currentProgram.getAddressFactory()
				.getDefaultAddressSpace().getAddress(arg);
			Function targetFunction = currentProgram.getFunctionManager()
				.getFunctionAt(target);
			println("TARGET " + target + " " +
				(targetFunction == null ? "<unnamed>" : targetFunction.getName()));
			ReferenceIterator refs = currentProgram.getReferenceManager()
				.getReferencesTo(target);
			while (refs.hasNext()) {
				Reference ref = refs.next();
				Function caller = currentProgram.getFunctionManager()
					.getFunctionContaining(ref.getFromAddress());
				println("  " + ref.getReferenceType() + " from=" +
					ref.getFromAddress() + " caller=" +
					(caller == null ? "<none>" : caller.getName() + " @ " +
					caller.getEntryPoint()));
			}
		}
	}
}
