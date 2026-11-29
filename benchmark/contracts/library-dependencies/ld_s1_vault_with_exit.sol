// SPDX-License-Identifier: MIT
pragma solidity 0.8.24;

// SAFE: uses delegatecall to a library but has its own direct withdrawal.
contract VaultWithExit {
    address immutable LIB;
    mapping(address => uint256) public balances;
    constructor(address l) { LIB = l; }
    function deposit() external payable { balances[msg.sender] += msg.value; }
    function withdraw() external {
        uint256 a = balances[msg.sender];
        balances[msg.sender] = 0;
        (bool ok, ) = msg.sender.call{value: a}("");
        require(ok);
    }
    function helper(bytes calldata data) external {
        (bool ok, ) = LIB.delegatecall(data);
        require(ok);
    }
}
