// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

contract ConstProxy {
    address constant TARGET = address(uint160(0xCAFE));
    receive() external payable {}
    fallback() external payable {
        (bool ok, ) = TARGET.delegatecall(msg.data);
        require(ok);
    }
}
