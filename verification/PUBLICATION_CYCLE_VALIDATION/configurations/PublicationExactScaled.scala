package publicationcycles
import org.chipsalliance.cde.config.Config
class PublicationExactScaled extends Config(new Config((site,here,up) => {
 case LUMIXED_PACKAGE.LUMIXEDParamsKey => up(LUMIXED_PACKAGE.LUMIXEDParamsKey).copy(ROUNDED_ACCUMULATION=false)
}) ++ new roundedaccuracy.RoundedB8RF4YS4ID8Scaled)
